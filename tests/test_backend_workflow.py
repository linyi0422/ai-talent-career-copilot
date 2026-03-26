import unittest
import uuid

from ai_talent import ProfileInterviewAgent, TalentBackendWorkflow
from ai_talent.backend_workflow import TALENT_LEXICON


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


class TalentBackendWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.workflow = TalentBackendWorkflow(llm_mode="rule")
        self.profile_packet = build_sample_profile_packet()

    def test_backend_workflow_generates_psych_and_career_packets(self) -> None:
        result = self.workflow.run(profile_packet=self.profile_packet)

        self.assertEqual(result["workflow_status"], "complete")
        self.assertIn("psych_packet", result)
        self.assertIn("career_packet", result)
        self.assertIn("narrative_packet", result)
        self.assertIn("creator_packet", result)
        self.assertIn("summary_packet", result)

        psych_packet = result["psych_packet"]
        career_packet = result["career_packet"]
        narrative_packet = result["narrative_packet"]
        creator_packet = result["creator_packet"]
        summary_packet = result["summary_packet"]

        self.assertEqual(psych_packet["packet_type"], "psych")
        self.assertGreaterEqual(len(psych_packet["payload"]["psych_hypotheses"]), 2)
        self.assertEqual(len(psych_packet["payload"]["talents"]), 5)
        self.assertGreaterEqual(len(psych_packet["payload"]["identity_anchors"]), 2)
        self.assertGreaterEqual(len(psych_packet["payload"]["work_style_signals"]), 2)

        self.assertEqual(career_packet["packet_type"], "career")
        self.assertGreaterEqual(len(career_packet["payload"]["career_paths"]), 2)
        self.assertGreaterEqual(len(career_packet["payload"]["recommended_path_ids"]), 1)
        self.assertGreaterEqual(len(career_packet["payload"]["next_steps"]), 3)

        self.assertEqual(narrative_packet["packet_type"], "narrative")
        self.assertGreaterEqual(len(narrative_packet["payload"]["narrative_themes"]), 2)
        self.assertGreaterEqual(len(narrative_packet["payload"]["narrative_variants"]), 2)
        self.assertGreaterEqual(len(narrative_packet["payload"]["positioning_keywords"]), 3)

        self.assertEqual(creator_packet["packet_type"], "creator")
        self.assertGreaterEqual(len(creator_packet["payload"]["content_directions"]), 2)
        self.assertGreaterEqual(len(creator_packet["payload"]["audience_hypotheses"]), 2)
        self.assertGreaterEqual(len(creator_packet["payload"]["operating_suggestions"]), 2)

        self.assertEqual(summary_packet["packet_type"], "summary")
        self.assertGreaterEqual(len(summary_packet["payload"]["top_takeaways"]), 2)
        self.assertGreaterEqual(len(summary_packet["payload"]["cross_agent_signals"]), 2)
        self.assertIn("summary_packet", summary_packet["payload"]["export_sections"])

    def test_backend_workflow_surfaces_expression_and_product_paths(self) -> None:
        result = self.workflow.run(profile_packet=self.profile_packet)
        career_paths = result["career_packet"]["payload"]["career_paths"]
        titles = [item["title"] for item in career_paths]

        self.assertTrue(any("表达" in title or "内容" in title for title in titles))
        self.assertTrue(any("产品" in title for title in titles))

        psych_labels = [item["label"] for item in result["psych_packet"]["payload"]["psych_hypotheses"]]
        talent_labels = [item["label"] for item in result["psych_packet"]["payload"]["talents"]]
        self.assertTrue(any("表达" in label for label in psych_labels))
        self.assertTrue(any("复杂协作" in label or "整合能力" in label for label in psych_labels))
        allowed_labels = {
            "高敏感", "高审美", "高共情", "高洞察", "强叙事感", "强整合力", "强表达欲", "高感知力", "高自驱",
            "结果导向", "目标感强", "学习力强", "适应力强", "抗压成长型", "反思力强", "连接能力强", "影响力潜质",
            "主体性强", "好奇心强", "创造力强", "共创型", "组织力强", "方法论意识强", "深度思考型", "体验感知强",
            "边界感强", "复盘能力强", "直觉强", "审题能力强", "迁移能力强",
        }
        allowed_labels = {item["label"] for item in TALENT_LEXICON}
        self.assertTrue(all(label in allowed_labels for label in talent_labels))

    def test_backend_workflow_generates_narrative_and_creator_outputs(self) -> None:
        result = self.workflow.run(profile_packet=self.profile_packet)

        narrative_packet = result["narrative_packet"]
        creator_packet = result["creator_packet"]

        self.assertTrue(
            any(
                marker in narrative_packet["payload"]["core_narrative"]
                for marker in ("重新定位", "表达", "职业咨询")
            )
        )
        self.assertTrue(
            any(
                variant["name"] in {"成长转向型", "复杂问题解释者", "表达型顾问原型"}
                for variant in narrative_packet["payload"]["narrative_variants"]
            )
        )
        self.assertTrue(
            any(
                direction["direction"] in {
                    "职业转型与自我定位内容",
                    "复杂问题解释型内容",
                    "真实经历驱动的成长复盘内容",
                }
                for direction in creator_packet["payload"]["content_directions"]
            )
        )
        self.assertGreaterEqual(creator_packet["payload"]["creator_fit_score"], 0.6)

    def test_backend_workflow_generates_export_summary_packet(self) -> None:
        result = self.workflow.run(profile_packet=self.profile_packet)
        summary_packet = result["summary_packet"]

        self.assertIn("职业重新定位", summary_packet["payload"]["summary_overview"])
        self.assertTrue(
            any(
                section in summary_packet["payload"]["export_sections"]
                for section in ("career_packet", "narrative_packet", "creator_packet")
            )
        )


if __name__ == "__main__":
    unittest.main()
