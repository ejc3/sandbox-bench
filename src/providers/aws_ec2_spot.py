"""AWS EC2 Spot benchmark adapter (us-east-2 and us-west-1).

Launches a tagged Project=sandbox-bench Spot instance (c7i.large / c6a.large,
2 vCPU / 4 GiB), waits for SSM agent online (zero inbound SSH ports), runs the
identical workload via SSM SendCommand, records live Spot hourly price from
DescribeSpotPriceHistory, and terminates unconditionally in destroy().
"""
from __future__ import annotations

import time
from typing import Any

import boto3
from botocore.exceptions import ClientError

from src.providers.base import ExecResult, SandboxProvider

INSTANCE_TYPES = ["c7i.large", "c6a.large", "c6i.large", "c7a.large"]


class AwsEc2SpotProvider(SandboxProvider):
    provider_id = "aws-ec2-spot"

    def _region_cfg(self) -> tuple[str, str, str, str]:
        if self.catalog["id"].endswith("west"):
            return (
                "us-west-1",
                self.env["SANDBOX_BENCH_WEST_SUBNET_ID"],
                self.env["SANDBOX_BENCH_WEST_SG_ID"],
                self.env["SANDBOX_BENCH_INSTANCE_PROFILE"],
            )
        return (
            "us-east-2",
            self.env["SANDBOX_BENCH_OHIO_SUBNET_ID"],
            self.env["SANDBOX_BENCH_OHIO_SG_ID"],
            self.env["SANDBOX_BENCH_INSTANCE_PROFILE"],
        )

    def _latest_al2023_ami(self, ssm) -> str:
        return ssm.get_parameter(
            Name="/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
        )["Parameter"]["Value"]

    def _live_spot_price(self, ec2, instance_type: str, az: str) -> float | None:
        try:
            hist = ec2.describe_spot_price_history(
                InstanceTypes=[instance_type],
                AvailabilityZone=az,
                ProductDescriptions=["Linux/UNIX"],
                MaxResults=5,
            ).get("SpotPriceHistory", [])
            if hist:
                return float(hist[0]["SpotPrice"])
        except Exception:
            pass
        return None

    def create(self, run_tag: str) -> dict[str, Any]:
        region, subnet_id, sg_id, profile = self._region_cfg()
        ec2 = boto3.client("ec2", region_name=region)
        ssm = boto3.client("ssm", region_name=region)
        ami = self._latest_al2023_ami(ssm)

        # Self-destruct safety net inside instance in case caller crashes before destroy()
        user_data = "#!/bin/bash\nshutdown -h +35 >/dev/null 2>&1 &\n"

        inst = None
        chosen_type = None
        last_err = None
        for itype in INSTANCE_TYPES:
            try:
                resp = ec2.run_instances(
                    ImageId=ami,
                    InstanceType=itype,
                    MinCount=1,
                    MaxCount=1,
                    SubnetId=subnet_id,
                    SecurityGroupIds=[sg_id],
                    IamInstanceProfile={"Name": profile},
                    InstanceMarketOptions={"MarketType": "spot", "SpotOptions": {"SpotInstanceType": "one-time"}},
                    InstanceInitiatedShutdownBehavior="terminate",
                    MetadataOptions={"HttpTokens": "required", "HttpEndpoint": "enabled"},
                    UserData=user_data,
                    TagSpecifications=[
                        {
                            "ResourceType": "instance",
                            "Tags": [
                                {"Key": "Name", "Value": f"sandbox-bench-{run_tag}"},
                                {"Key": "Project", "Value": "sandbox-bench"},
                                {"Key": "Purpose", "Value": "sandbox-bench"},
                            ],
                        }
                    ],
                )
                inst = resp["Instances"][0]
                chosen_type = itype
                break
            except ClientError as exc:
                last_err = exc
                continue
        if inst is None:
            raise RuntimeError(f"EC2 Spot launch failed in {region}: {last_err}")

        iid = inst["InstanceId"]
        az = (inst.get("Placement") or {}).get("AvailabilityZone", "")
        handle = {
            "id": iid,
            "region": region,
            "instance_type": chosen_type,
            "az": az,
            "spot_price_hr": self._live_spot_price(ec2, chosen_type, az),
        }

        # Wait for SSM agent Online (replaces SSH completely)
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            info = ssm.describe_instance_information(
                Filters=[{"Key": "InstanceIds", "Values": [iid]}]
            ).get("InstanceInformationList", [])
            if info and info[0].get("PingStatus") == "Online":
                return handle
            time.sleep(2.0)

        # Clean up if SSM never came online
        self.destroy(handle)
        raise TimeoutError(f"EC2 Spot {iid} ({region}) never became SSM-online within 240s")

    def exec(self, handle: dict[str, Any], cmd: str, timeout_s: int = 120) -> ExecResult:
        ssm = boto3.client("ssm", region_name=handle["region"])
        send = ssm.send_command(
            InstanceIds=[handle["id"]],
            DocumentName="AWS-RunShellScript",
            Parameters={"commands": [cmd], "executionTimeout": [str(timeout_s)]},
        )
        cid = send["Command"]["CommandId"]
        deadline = time.monotonic() + timeout_s + 20
        while time.monotonic() < deadline:
            try:
                inv = ssm.get_command_invocation(CommandId=cid, InstanceId=handle["id"])
            except ClientError as exc:
                if exc.response["Error"]["Code"] == "InvocationDoesNotExist":
                    time.sleep(0.4)
                    continue
                raise
            st = inv["Status"]
            if st in {"Success", "Failed", "TimedOut", "Cancelled"}:
                return ExecResult(
                    exit_code=int(inv.get("ResponseCode", 1 if st != "Success" else 0)),
                    stdout=inv.get("StandardOutputContent") or "",
                    stderr=inv.get("StandardErrorContent") or "",
                )
            time.sleep(0.4)
        raise TimeoutError(f"SSM command {cid} timed out on {handle['id']}")

    def read_cost(self, handle: dict[str, Any]) -> tuple[float | None, float | None, str | None]:
        p = handle.get("spot_price_hr")
        return (None, p, "live-spot" if p is not None else None)

    def destroy(self, handle: dict[str, Any]) -> None:
        ec2 = boto3.client("ec2", region_name=handle["region"])
        ec2.terminate_instances(InstanceIds=[handle["id"]])
