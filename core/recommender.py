from typing import List, Tuple
from core.models import ActionItem, MissingInfoItem

def recommendations(category: str) -> Tuple[List[ActionItem], List[MissingInfoItem]]:
    actions: List[ActionItem] = []
    missing: List[MissingInfoItem] = []

    if category == "TEST_FAILURE":
        actions = [
            ActionItem(step=1, action="Open the failing test and line number shown in logs.", reason="Quickest way to confirm the assertion mismatch."),
            ActionItem(step=2, action="Re-run only the failing test locally or in CI with more logs.", reason="Reduces noise and speeds diagnosis."),
            ActionItem(step=3, action="Check recent code changes affecting the endpoint/service used by the test.", reason="Most test failures are caused by recent behavior change."),
            ActionItem(step=4, action="If flaky, run the same test 5–10 times to confirm intermittency.", reason="Determines whether to fix logic or quarantine flakiness.")
        ]
        missing = [
            MissingInfoItem(
                need="Surefire reports (TEST-*.xml) if available",
                why="Gives structured failure details and stack trace per test.",
                example_command="ls -1 target/surefire-reports/ | head"
            )
        ]

    elif category == "MAVEN_DEPENDENCY":
        actions = [
            ActionItem(step=1, action="Check which dependency/artifact cannot be resolved.", reason="Pinpoints the repository or version issue."),
            ActionItem(step=2, action="Verify repository credentials/network connectivity.", reason="Common cause is auth or proxy issues."),
            ActionItem(step=3, action="Try forcing dependency update.", reason="Refreshes cached metadata."),
        ]
        missing = [
            MissingInfoItem(
                need="Exact 'Could not resolve' lines and repository URL",
                why="Needed to determine if it's a version missing vs auth/network issue.",
                example_command="grep -n \"Could not\" -n maven.log | head"
            )
        ]

    elif category in ["K8S_CRASH_LOOP", "K8S_PROBE_FAIL"]:
        actions = [
            ActionItem(step=1, action="Describe the failing pod to see container state and events.", reason="Shows probe failures, image errors, and restarts."),
            ActionItem(step=2, action="Fetch container logs for the crashing container.", reason="Application logs usually reveal the actual crash cause."),
            ActionItem(step=3, action="Verify readiness/liveness probe path, port, and response codes.", reason="Misconfigured probes cause healthy apps to restart."),
            ActionItem(step=4, action="Check ConfigMaps/Secrets and env vars used by the container.", reason="Missing config is a common CrashLoop trigger."),
        ]
        missing = [
            MissingInfoItem(
                need="kubectl describe pod <pod> output",
                why="Contains events and exact reasons for restarts and probe failures.",
                example_command="kubectl describe pod <pod-name> -n <namespace>"
            ),
            MissingInfoItem(
                need="kubectl logs <pod> -c <container> --previous output",
                why="Previous container logs show why it crashed before restart.",
                example_command="kubectl logs <pod-name> -n <namespace> --previous"
            )
        ]

    elif category == "K8S_IMAGE_PULL":
        actions = [
            ActionItem(step=1, action="Check image name/tag and confirm it exists in registry.", reason="Most ImagePullBackOff issues are wrong tag or missing image."),
            ActionItem(step=2, action="Verify imagePullSecrets and IAM permissions.", reason="Private registries require auth."),
            ActionItem(step=3, action="Describe pod to see exact image pull error.", reason="It will show auth vs not found vs network errors.")
        ]
        missing = [
            MissingInfoItem(
                need="kubectl describe pod output",
                why="Shows exact pull error message from kubelet.",
                example_command="kubectl describe pod <pod-name> -n <namespace>"
            )
        ]

    else:
        actions = [
            ActionItem(step=1, action="Collect the last 200 lines of the failing stage logs.", reason="Helps identify the true failure signature."),
            ActionItem(step=2, action="Identify whether failure is build/test or deploy-related.", reason="Guides next diagnostics commands."),
        ]
        missing = [
            MissingInfoItem(
                need="Full failing stage logs",
                why="Current evidence is insufficient to confidently classify the issue.",
                example_command="tail -n 200 <logfile>"
            )
        ]

    return actions, missing
