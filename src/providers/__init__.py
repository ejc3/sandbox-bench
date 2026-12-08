"""Provider adapter registry."""
from __future__ import annotations

from src.providers.aws_ec2_spot import AwsEc2SpotProvider
from src.providers.aws_lambda import AwsLambdaProvider
from src.providers.base import SandboxProvider
from src.providers.fcvm_ref import FcvmReferenceProvider
from src.providers.instabox import InstaBoxProvider
from src.providers.local_runner import LocalRunnerProvider
from src.providers.pluggable import (
    BlaxelProvider,
    CloudflareSandboxProvider,
    DaytonaProvider,
    E2BProvider,
    FlyMachinesProvider,
    KoyebProvider,
    ModalProvider,
    SpritesProvider,
    UpstashBoxProvider,
)
from src.providers.vercel_sandbox import VercelSandboxProvider

ADAPTERS: dict[str, type[SandboxProvider]] = {
    "instabox": InstaBoxProvider,
    "vercel_sandbox": VercelSandboxProvider,
    "aws_lambda": AwsLambdaProvider,
    "aws_ec2_spot": AwsEc2SpotProvider,
    "local_runner": LocalRunnerProvider,
    "fcvm_ref": FcvmReferenceProvider,
    "cloudflare_sandbox": CloudflareSandboxProvider,
    "e2b": E2BProvider,
    "daytona": DaytonaProvider,
    "modal": ModalProvider,
    "fly_machines": FlyMachinesProvider,
    "blaxel": BlaxelProvider,
    "koyeb": KoyebProvider,
    "sprites": SpritesProvider,
    "upstash_box": UpstashBoxProvider,
}
