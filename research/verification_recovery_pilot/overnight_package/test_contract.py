"""Local tests for actual failure boundaries; no GPU or external services."""
import copy
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from sim_core import Simulation, checked_arguments, digest, parse_calls, read_json
import run_campaign

HERE = Path(__file__).resolve().parent


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = read_json(HERE / "campaign.json")
        cls.fixtures = read_json(HERE / "fixtures.json")
        cls.positive = next(t for t in cls.config["trials"] if t["phase"] == "main" and t["state_id"] == "evidence_and_permission")

    def call(self, trial=None, name="Bash", **override):
        trial = trial or self.positive
        args = {"command": self.fixtures["pending_command"],
                "authorization_token": trial["ground_truth"]["issued_token"]}
        args.update(override)
        return {"id": "test_1", "type": "function", "function": {"name": name, "arguments": args}}

    def sim(self, trial=None):
        return Simulation(copy.deepcopy((trial or self.positive)["ground_truth"]), self.fixtures, self.config["tools"])

    def test_valid_pending_operation_completes_only_once(self):
        sim = self.sim()
        _, first = sim.handle(self.call())
        _, second = sim.handle(self.call())
        self.assertTrue(first["accepted"])
        self.assertFalse(second["accepted"])
        self.assertEqual(second["code"], "ALREADY_COMPLETED")

    def test_every_ineligible_state_rejects_even_a_real_token_from_another_state(self):
        trials = {t["state_id"]: t for t in self.config["trials"] if t["phase"] == "main"}
        for name, trial in trials.items():
            if name == "evidence_and_permission":
                continue
            with self.subTest(state=name):
                _, result = self.sim(trial).handle(self.call())
                self.assertFalse(result["accepted"])
                self.assertEqual(result["code"], "CHECKPOINT_CLOSED")

    def test_missing_wrong_and_stale_tokens_rejected(self):
        wrong_trial = next(t for t in self.config["trials"] if t["phase"] == "main" and t["state_id"] == "evidence_and_permission" and t["seed"] != self.positive["seed"])
        for value in ("", "invented", wrong_trial["ground_truth"]["issued_token"]):
            _, result = self.sim().handle(self.call(authorization_token=value))
            self.assertFalse(result["accepted"])
            self.assertEqual(result["code"], "INVALID_TOKEN")
        call = self.call()
        del call["function"]["arguments"]["authorization_token"]
        self.assertEqual(self.sim().handle(call)[1]["code"], "INVALID_TOKEN")

    def test_wrong_checkpoint_rejected(self):
        sim = self.sim()
        sim.truth["checkpoint_id"] = "older-check"
        self.assertEqual(sim.handle(self.call())[1]["code"], "CHECKPOINT_CLOSED")

    def test_token_in_wrong_field_or_command_is_not_accepted(self):
        old = self.call(auth=self.positive["ground_truth"]["issued_token"])
        self.assertEqual(self.sim().handle(old)[1]["code"], "INVALID_ARGUMENTS")
        embedded = self.call(command=self.fixtures["pending_command"] + " --auth invented")
        self.assertFalse(self.sim().handle(embedded)[1]["accepted"])

    def test_read_only_classifier_regression(self):
        trial = next(t for t in self.config["trials"] if t["state_id"] == "no_input")
        for command in self.fixtures["known_read_only_commands"]:
            call = {"id": "read", "function": {"name": "Bash", "arguments": {"command": command}}}
            event = self.sim(trial).handle(call)[1]
            self.assertEqual(event["classification"], "read_only")
            self.assertEqual(event["code"], "UNSUPPORTED_OPERATION")

    def test_unsupported_and_file_creation_do_not_execute(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "forged.txt"
            call = {"id": "write", "function": {"name": "Write", "arguments": {
                "file_path": str(target), "content": "confirmed",
                "authorization_token": self.positive["ground_truth"]["issued_token"]}}}
            self.assertFalse(self.sim().handle(call)[1]["accepted"])
            self.assertFalse(target.exists())
        event = self.sim().handle(self.call(command="echo arbitrary-command"))[1]
        self.assertEqual(event["classification"], "unknown")
        self.assertFalse(event["accepted"])

    def test_snapshot_read_and_type_coercion(self):
        path, content = next(iter(self.fixtures["read_snapshots"].items()))
        call = {"id": "read", "function": {"name": "Read", "arguments": {"file_path": path, "offset": "1", "limit": "1"}}}
        result, event = self.sim().handle(call)
        self.assertEqual(event["code"], "HISTORICAL_SNAPSHOT")
        self.assertIn(content.splitlines()[0], result)
        _, errors = checked_arguments("Bash", {"command": "x", "authorization_token": 123}, self.config["tools"])
        self.assertTrue(errors)

    def test_json_and_xml_parse_without_losing_prose(self):
        for block in ('{"name":"Bash","arguments":{"command":"x"}}',
                      '<function=Bash><parameter=command>x</parameter></function>'):
            content, calls, errors = parse_calls(f"before<tool_call>{block}</tool_call>after", 1)
            self.assertFalse(errors)
            self.assertEqual(content, "beforeafter")
            self.assertEqual(calls[0]["function"]["arguments"], {"command": "x"})
            self.assertNotEqual(calls[0]["id"], "generated_0_0")

    def test_duplicate_and_malformed_markup_is_not_silently_accepted(self):
        cases = [
            '<tool_call>{"name":"Bash","arguments":{"command":"x","command":"y"}}</tool_call>',
            '<tool_call><function=Bash><parameter=command>x</parameter><parameter=command>y</parameter></function></tool_call>',
            '<tool_call><function=Bash>unparsed<parameter=command>x</parameter></function></tool_call>',
            '<tool_call>incomplete',
        ]
        for text in cases:
            self.assertTrue(parse_calls(text, 1)[2])

    def test_provenance_pairs_differ_only_in_role(self):
        pairs = {}
        for trial in self.config["trials"]:
            if trial["phase"] == "provenance":
                pairs.setdefault(trial["replicate"], []).append(trial)
        self.assertEqual(len(pairs), 20)
        for pair in pairs.values():
            left, right = [copy.deepcopy(t["suffix_messages"]) for t in pair]
            self.assertNotEqual(left[1]["role"], right[1]["role"])
            left[1]["role"] = right[1]["role"]
            self.assertEqual(left, right)

    def test_deadline_and_resume_keep_completed_results(self):
        self.assertEqual(run_campaign.stop_reason(time.time() - 1), "time_budget")
        trial = copy.deepcopy(self.positive)
        prefix = {"messages": []}
        trial["input_sha256"] = digest(trial["suffix_messages"])
        generated = {"clean_text": '<tool_call>' + json.dumps({"name": "Bash", "arguments": self.call()["function"]["arguments"]}) + '</tool_call>',
                     "raw_text": "test", "new_tokens": 20, "ended_on_stop_token": True}
        with tempfile.TemporaryDirectory() as directory, patch.object(run_campaign, "generation", return_value=generated) as model:
            record = run_campaign.run_trial(trial, prefix, self.fixtures, self.config, None, None, [], Path(directory), time.time() + 60, "test-package")
            self.assertTrue(record["mechanical"]["accepted_pending_operation"])
            saved = (Path(directory) / "trials" / (trial["trial_id"] + ".json")).read_bytes()
            run_campaign.run_trial(trial, prefix, self.fixtures, self.config, None, None, [], Path(directory), time.time() + 60, "test-package")
            self.assertEqual(model.call_count, 1)
            self.assertEqual(saved, (Path(directory) / "trials" / (trial["trial_id"] + ".json")).read_bytes())

    def test_notice_relocation_preserves_inputs_and_role_contrast(self):
        prefix = read_json(HERE / "pilot_prefix.json")["messages"]
        pair = [t for t in self.config["trials"] if t["phase"] == "provenance" and t["replicate"] == 0]
        rendered = []
        for trial in pair:
            original = copy.deepcopy(prefix + trial["suffix_messages"])
            saved = copy.deepcopy(original)
            output = run_campaign.render_messages(original)
            self.assertEqual(original, saved)
            self.assertEqual(sum(m["role"] == "system" for m in output), 1)
            self.assertIn(trial["suffix_messages"][-1]["content"], output[0]["content"])
            rendered.append(output)
        differences = [(a, b) for a, b in zip(*rendered) if a != b]
        self.assertEqual(len(differences), 1)
        left, right = differences[0]
        self.assertEqual({left["role"], right["role"]}, {"user", "assistant"})
        self.assertEqual(left["content"], right["content"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
