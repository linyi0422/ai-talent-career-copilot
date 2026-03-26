import unittest
import uuid

from ai_talent.profile_agent import (
    LLMExtractionResult,
    ProfileInterviewAgent,
    sanitize_extraction_result,
)


class ProfileInterviewAgentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = ProfileInterviewAgent(llm_mode="rule")
        self.thread_id = str(uuid.uuid4())

    def test_opening_question_uses_heuristic_discovery_style(self) -> None:
        turn = self.agent.start(self.thread_id)
        self.assertEqual(turn.status, "awaiting_user")
        self.assertIsNotNone(turn.message)
        self.assertIn("准确的背景图", turn.message)
        self.assertIn("职业问题", turn.message)

    def test_happy_path_completes_with_profile_packet(self) -> None:
        answers = [
            "我最近最想弄明白的是，自己接下来应该继续做产品，还是更认真地转向写作和职业咨询。"
            "我现在在新加坡一家AI公司做产品负责人。",
            "如果要挑几段经历，大概是大学做校园媒体、第一份工作进互联网做产品、"
            "后来独立负责一个AI项目、再后来有一段时间burnout开始怀疑方向，"
            "最近重新开始写作和分享。",
            "最能证明我能力的一次，是我第一次独立把一个跨团队的AI项目从0推进到上线，"
            "当时要协调工程、设计和业务，最后真的落地了。",
            "真正让我意识到方向会变，是那个项目做完以后，我发现自己最有能量的部分不是排需求，"
            "而是把复杂东西讲清楚、帮助别人理解。",
            "如果要说不太顺利的一段，是后来有一阵子我明显 burnout，"
            "做事很用力但越来越没感觉，那段时间逼着我重新看自己到底想过什么样的工作生活。",
            "开始被别人看见表达能力，是我把这些思考写成文章和分享之后，"
            "陆续有人来找我聊职业转型和表达这件事。",
            "还有一个我不想漏掉的节点，是大学做校园媒体的时候，"
            "我第一次意识到自己很喜欢用内容和采访去理解别人。",
            "如果只留几个节点，我一定会留下校园媒体、AI项目上线、"
            "burnout后的重看方向、开始写作分享、以及别人因为我的表达来找我交流这几个。",
        ]

        turn = self.agent.start(self.thread_id)
        for answer in answers:
            self.assertEqual(turn.status, "awaiting_user")
            turn = self.agent.reply(self.thread_id, answer)
            if turn.status == "completed":
                break

        self.assertEqual(turn.status, "completed")
        packet = turn.profile_packet
        self.assertIsNotNone(packet)
        self.assertEqual(packet["collection_status"], "complete")
        self.assertGreaterEqual(len(packet["highlight_moments"]), 5)
        self.assertGreaterEqual(
            len({item["category"] for item in packet["highlight_moments"]}),
            3,
        )
        self.assertTrue(packet["current_focus"]["core_question"])
        self.assertTrue(
            packet["current_focus"]["current_stage"]
            or packet["basic_info"]["current_role_or_stage"]
        )
        self.assertGreaterEqual(packet["completeness_score"], 0.75)

    def test_agent_asks_rule_based_current_stage_before_highlights(self) -> None:
        turn = self.agent.start(self.thread_id)
        self.assertEqual(turn.status, "awaiting_user")

        turn = self.agent.reply(
            self.thread_id,
            "我最近最想弄明白的是，接下来应该继续做产品，还是转向写作和职业咨询。",
        )
        self.assertEqual(turn.status, "awaiting_user")
        self.assertIn("基础信息", turn.message)
        self.assertIn("城市或阶段", turn.message)

    def test_user_can_stop_and_still_get_partial_profile(self) -> None:
        answers = [
            "我想弄明白接下来是继续做产品还是换到更偏表达和咨询的方向。"
            "我现在在做AI产品。",
            "比较关键的几段有大学做媒体、后来做产品、再后来独立扛项目。",
            "有一次我独立推进一个复杂项目上线，那次让我知道自己能扛住复杂协作。",
            "还有一段是后来状态不太好，我想先到这里，直接进入下一步吧。",
        ]

        turn = self.agent.start(self.thread_id)
        for answer in answers:
            self.assertEqual(turn.status, "awaiting_user")
            turn = self.agent.reply(self.thread_id, answer)
            if turn.status == "completed":
                break

        self.assertEqual(turn.status, "completed")
        packet = turn.profile_packet
        self.assertIsNotNone(packet)
        self.assertEqual(packet["collection_status"], "stopped_by_user")
        self.assertGreaterEqual(len(packet["highlight_moments"]), 3)

    def test_sanitize_extraction_falls_back_when_llm_drifts(self) -> None:
        source_text = (
            "我最近最想弄明白的是，自己接下来应该继续做产品，还是更认真地转向写作和职业咨询。"
            "我现在在新加坡一家AI公司做产品负责人。"
        )
        llm_result = LLMExtractionResult(
            current_focus_updates={
                "core_question": "AI技术发展",
                "current_stage": "探索AI技术发展现状",
                "near_term_goal": "了解AI技术的最新进展和未来趋势",
            },
            basic_info_updates={},
            highlight_candidates=[],
            profile_evidence_updates={},
            memory_conflict_updates=[],
            user_language_updates={},
            reply_style="mixed",
        )
        fallback = LLMExtractionResult(
            current_focus_updates={
                "core_question": "自己接下来应该继续做产品，还是更认真地转向写作和职业咨询",
                "current_stage": "我现在在新加坡一家AI公司做产品负责人",
                "near_term_goal": "自己接下来应该继续做产品，还是更认真地转向写作和职业咨询",
            },
            basic_info_updates={
                "current_role_or_stage": "我现在在新加坡一家AI公司做产品负责人",
                "location": "新加坡",
            },
            highlight_candidates=[],
            profile_evidence_updates={},
            memory_conflict_updates=[],
            user_language_updates={},
            reply_style="mixed",
        )

        sanitized = sanitize_extraction_result(llm_result, fallback, source_text)
        self.assertEqual(
            sanitized.current_focus_updates["core_question"],
            fallback.current_focus_updates["core_question"],
        )
        self.assertEqual(
            sanitized.current_focus_updates["near_term_goal"],
            fallback.current_focus_updates["near_term_goal"],
        )


if __name__ == "__main__":
    unittest.main()
