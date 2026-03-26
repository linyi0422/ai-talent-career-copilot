from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

# Allow `python examples/backend_eval_demo.py` from the repo root.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai_talent import ProfileInterviewAgent, TalentBackendWorkflow, evaluate_workflow_output


def build_sample_profile_packet() -> dict:
    agent = ProfileInterviewAgent(llm_mode="rule")
    thread_id = str(uuid.uuid4())
    answers = [
        "我最近最想弄明白的是，自己接下来应该继续做产品，还是更认真地转向写作和职业咨询。",
        "我现在在新加坡一家AI公司做产品负责人。",
        "如果要挑几段经历，大概是大学做校园媒体、第一份工作进互联网做产品、后来独立负责一个AI项目、再后来有一段时间burnout开始怀疑方向、最近重新开始写作和分享。",
        "最能证明我能力的一次，是我第一次独立把一个跨团队的AI项目从0推进到上线。",
        "真正让我意识到方向会变，是项目做完以后，我发现自己最有能量的部分不是排需求，而是把复杂东西讲清楚、帮助别人理解。",
        "如果要说不太顺利的一段，是后来有一阵子我明显 burnout，那段时间逼着我重新看自己到底想过什么样的工作生活。",
        "开始被别人看见表达能力，是我把这些思考写成文章和分享之后，陆续有人来找我聊职业转型和表达这件事。",
        "还有一个我不想漏掉的节点，是大学做校园媒体的时候，我第一次意识到自己很喜欢用内容和采访去理解别人。",
        "如果只留几个节点，我一定会留下校园媒体、AI项目上线、burnout后的重看方向、开始写作分享、以及别人因为我的表达来找我交流这几个。",
    ]

    turn = agent.start(thread_id)
    for answer in answers:
        turn = agent.reply(thread_id, answer)
        if turn.status == "completed":
            break

    if turn.profile_packet is None:
        raise RuntimeError("Expected a completed profile packet.")
    return turn.profile_packet


def main() -> None:
    workflow = TalentBackendWorkflow(llm_mode="auto")
    result = workflow.run(profile_packet=build_sample_profile_packet())
    report = evaluate_workflow_output(result)

    print("=== Workflow Eval ===")
    print(json.dumps(report.model_dump(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
