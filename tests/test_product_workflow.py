import unittest
import uuid

from ai_talent import AITalentProductWorkflow, ProfileInterviewAgent


def build_sample_profile_packet() -> dict:
    agent = ProfileInterviewAgent(llm_mode="rule")
    thread_id = str(uuid.uuid4())
    answers = [
        "我最近最想弄明白的是，自己接下来应该继续做产品，还是更认真地转向写作和职业咨询。",
        "我现在在新加坡一家AI公司做产品负责人。",
        "如果要挑几段经历，大概是大学做校园媒体、第一份工作进互联网做产品、后来独立负责一个AI项目、再后来有一段时间burnout开始怀疑方向、最近重新开始写作和分享。",
        "最能证明我能力的一次，是我第一次独立把一个跨团队的AI项目从0推进到上线，当时要协调工程、设计和业务，最后真的落地了。",
        "真正让我意识到方向会变，是那个项目做完以后，我发现自己最有能量的部分不是排需求，而是把复杂东西讲清楚、帮助别人理解。",
        "如果要说不太顺利的一段，是后来有一阵子我明显 burnout，做事很用力但越来越没感觉，那段时间逼着我重新看自己到底想过什么样的工作生活。",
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
        raise AssertionError("Expected a completed profile packet.")
    return turn.profile_packet


class AITalentProductWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.workflow = AITalentProductWorkflow()
        self.profile_packet = build_sample_profile_packet()

    def test_product_workflow_generates_four_packets(self) -> None:
        result = self.workflow.run(profile_packet=self.profile_packet)

        self.assertEqual(result["workflow_status"], "complete")
        self.assertIn("intake_packet", result)
        self.assertIn("narrative_packet_v2", result)
        self.assertIn("workplace_strength_packet", result)
        self.assertIn("creator_strength_packet_v2", result)

        self.assertEqual(result["intake_packet"]["packet_type"], "intake")
        self.assertEqual(result["narrative_packet_v2"]["packet_type"], "narrative_v2")
        self.assertEqual(result["workplace_strength_packet"]["packet_type"], "workplace_strength")
        self.assertEqual(result["creator_strength_packet_v2"]["packet_type"], "creator_strength_v2")

    def test_intake_packet_captures_goal_tension_and_unresolved_questions(self) -> None:
        result = self.workflow.run(profile_packet=self.profile_packet)
        intake_packet = result["intake_packet"]

        self.assertTrue(any("产品" in item for item in intake_packet["career_goal"]))
        self.assertTrue(any("写作" in item or "咨询" in item for item in intake_packet["career_goal"]))
        self.assertTrue(any("摇摆" in item for item in intake_packet["constraints"]))
        self.assertTrue(any("表达" in item or "讲清楚" in item for item in intake_packet["strength_signals"]))
        self.assertGreaterEqual(len(intake_packet["unresolved_questions"]), 2)

    def test_product_workflow_surfaces_expression_workplace_and_creator_signals(self) -> None:
        result = self.workflow.run(profile_packet=self.profile_packet)
        narrative_packet = result["narrative_packet_v2"]
        workplace_packet = result["workplace_strength_packet"]
        creator_packet = result["creator_strength_packet_v2"]

        self.assertTrue(
            any(marker in narrative_packet["core_narrative"] for marker in ("表达", "职业咨询", "内容"))
        )
        workplace_strength_names = [item["strength"] for item in workplace_packet["core_strengths"]]
        self.assertTrue(any("跨团队" in item or "表达" in item for item in workplace_strength_names))

        creator_directions = [item["direction"] for item in creator_packet["content_direction_hypotheses"]]
        self.assertTrue(any("职业转型" in item for item in creator_directions))
        self.assertTrue(any("AI 产品人" in item or "知识工作" in item for item in creator_directions))
        self.assertGreaterEqual(len(creator_packet["creator_risks"]), 2)


class AITalentProductWorkflowModeTests(unittest.TestCase):
    def test_auto_mode_falls_back_to_rule_without_api_key(self) -> None:
        import os
        original = os.environ.pop("DEEPSEEK_API_KEY", None)
        try:
            workflow = AITalentProductWorkflow(llm_mode="auto")
            result = workflow.run(profile_packet=build_sample_profile_packet())
            self.assertEqual(result["workflow_status"], "complete")
            self.assertIn("intake_packet", result)
            self.assertIn("narrative_packet_v2", result)
        finally:
            if original is not None:
                os.environ["DEEPSEEK_API_KEY"] = original

    def test_deepseek_mode_raises_without_api_key(self) -> None:
        import os
        from unittest.mock import patch
        original = os.environ.pop("DEEPSEEK_API_KEY", None)
        try:
            with patch("ai_talent.product_workflow.load_dotenv"):
                with self.assertRaises(ValueError):
                    AITalentProductWorkflow(llm_mode="deepseek")
        finally:
            if original is not None:
                os.environ["DEEPSEEK_API_KEY"] = original


if __name__ == "__main__":
    unittest.main()
