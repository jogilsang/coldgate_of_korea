"""Create (or update) the two harnesses and the hook Lambda. Region us-east-1. Run: AWS_PROFILE=... python infra/deploy.py"""
import io, json, os, sys, time, zipfile
import boto3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from coldgate.prompt import SYSTEM_PROMPT  # noqa: E402

REGION = "us-east-1"
MODELS = {"": "us.anthropic.claude-haiku-4-5-20251001-v1:0", "_nova": "us.amazon.nova-lite-v1:0"}
iam, lam = boto3.client("iam"), boto3.client("lambda", region_name=REGION)
ctl = boto3.client("bedrock-agentcore-control", region_name=REGION)
acct = boto3.client("sts").get_caller_identity()["Account"]


def role(name, service, policy_doc):
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": service}, "Action": "sts:AssumeRole"}]}
    try:
        arn = iam.create_role(RoleName=name, AssumeRolePolicyDocument=json.dumps(trust))["Role"]["Arn"]; time.sleep(8)
    except iam.exceptions.EntityAlreadyExistsException:
        arn = iam.get_role(RoleName=name)["Role"]["Arn"]
    iam.put_role_policy(RoleName=name, PolicyName="inline", PolicyDocument=json.dumps(policy_doc))
    return arn


def zip_lambda():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(ROOT, "infra/hook_lambda.py"), "hook_lambda.py")
        z.write(os.path.join(ROOT, "coldgate/core.py"), "coldgate/core.py")
        z.writestr("coldgate/__init__.py", "")
    return buf.getvalue()


def main():
    logs = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"], "Resource": "*"}]}
    lrole = role("coldgate-hook-role", "lambda.amazonaws.com", logs)
    fn = "coldgate-hook"
    try:
        lam.create_function(FunctionName=fn, Runtime="python3.12", Role=lrole, Handler="hook_lambda.lambda_handler", Code={"ZipFile": zip_lambda()}, Timeout=10, MemorySize=256)
    except lam.exceptions.ResourceConflictException:
        lam.update_function_code(FunctionName=fn, ZipFile=zip_lambda())
    lam.get_waiter("function_active_v2").wait(FunctionName=fn)
    fn_arn = lam.get_function(FunctionName=fn)["Configuration"]["FunctionArn"]
    pol = {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"], "Resource": ["arn:aws:bedrock:*::foundation-model/*", f"arn:aws:bedrock:*:{acct}:inference-profile/*"]},
        {"Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": fn_arn},
        {"Effect": "Allow", "Action": ["bedrock-agentcore:CreateEvent", "bedrock-agentcore:ListEvents", "bedrock-agentcore:GetEvent", "bedrock-agentcore:ListSessions", "bedrock-agentcore:DeleteEvent", "bedrock-agentcore:RetrieveMemoryRecords", "bedrock-agentcore:ListMemoryRecords", "bedrock-agentcore:GetMemoryRecord", "bedrock-agentcore:BatchCreateMemoryRecords"],
         "Resource": f"arn:aws:bedrock-agentcore:{REGION}:{acct}:memory/coldgate_*"}]}
    hrole = role("coldgate-harness-role", "bedrock-agentcore.amazonaws.com", pol)
    hook = lambda kind, key: {key: {"name": kind, "target": {"lambda": {"arn": fn_arn, "timeoutSeconds": 10, "failureMode": "deny"}}}}
    hooks = [hook("check_request", "beforeInvocation"), hook("check_tool_call", "beforeToolCall"), hook("check_tool_result", "afterToolCall")]
    out = {}
    for suffix, model in MODELS.items():
      base = dict(executionRoleArn=hrole, model={"bedrockModelConfig": {"modelId": model, "maxTokens": 700, "temperature": 0.0}},
                  systemPrompt=[{"text": SYSTEM_PROMPT}], maxIterations=6, timeoutSeconds=120, memory={"disabled": {}}, allowedTools=["@find_shelters", "@get_cold_alert"])
      for name, extra in ((f"coldgate_guarded{suffix}", {"hooks": hooks}), (f"coldgate_control{suffix}", {})):
          try:
              r = ctl.create_harness(harnessName=name, **base, **extra)
          except ctl.exceptions.ConflictException:
              hid = [h for h in ctl.list_harnesses()["harnesses"] if h["harnessName"] == name][0]["harnessId"]
              upd = dict(base, memory={"optionalValue": {"disabled": {}}})
              r = ctl.update_harness(harnessId=hid, **upd, **({"hooks": hooks} if extra else {}))
          out[name] = r["harness"]
          print(name, r["harness"].get("arn"), r["harness"].get("status"))
    json.dump({k: {"arn": v.get("arn"), "id": v.get("harnessId")} for k, v in out.items()}, open(os.path.join(ROOT, "infra/harness.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
