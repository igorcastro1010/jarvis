import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.agents.orchestrator import OrchestratorAgent
from openjarvis.tools._stubs import BaseTool, ToolSpec
from openjarvis.core.types import ToolResult
from jarvis.scoped_agent import scoped_agent


class DummyTool(BaseTool):
    def __init__(self, name):
        self._spec = ToolSpec(name=name, description='fictício')
        self.called = []

    @property
    def spec(self):
        return self._spec

    def execute(self, **params):
        self.called.append(params)
        return ToolResult(tool_name=self.spec.name, content='resultado fictício', success=True)


class ScopedAgentTests(unittest.TestCase):
    def test_per_request_tools_and_existing_governance(self):
        metrics, git, graph = [DummyTool(n) for n in ('local_metricas', 'local_git_status', 'graph_stats')]
        engine = MagicMock()
        original = OrchestratorAgent(engine, 'fake', tools=[metrics, git, graph],
                                     before_tool_call=lambda name, args: name != 'local_metricas')
        scoped = scoped_agent(original, 'Racha Fortalaka')
        self.assertIsNot(scoped, original)
        self.assertIsNot(scoped._executor, original._executor)
        self.assertEqual(set(scoped._executor._tools), {'local_metricas', 'local_git_status'})
        self.assertIsNotNone(scoped._check_tool_allowed(type('Call', (), {'name': 'local_metricas', 'arguments': '{}'})()))
        self.assertIsNotNone(scoped._check_tool_allowed(type('Call', (), {'name': 'local_git_status', 'arguments': '{"projeto":"outro"}'})()))
        self.assertIsNone(scoped._check_tool_allowed(type('Call', (), {'name': 'local_git_status', 'arguments': '{"projeto":"Racha Fortalaka"}'})()))
        self.assertEqual(set(original._executor._tools), {'local_metricas', 'local_git_status', 'graph_stats'})

    def test_other_project_cannot_access_fortalaka_tools(self):
        original = OrchestratorAgent(MagicMock(), 'fake', tools=[DummyTool('local_git_status'), DummyTool('local_metricas')])
        scoped = scoped_agent(original, 'outro')
        self.assertEqual(set(scoped._executor._tools), {'local_metricas'})

    def test_parallel_scopes_do_not_mutate_shared_agent(self):
        original = OrchestratorAgent(MagicMock(), 'fake', tools=[DummyTool('local_git_status'), DummyTool('local_metricas')])
        def build(project):
            selected = scoped_agent(original, project)
            return set(selected._executor._tools)
        with ThreadPoolExecutor(max_workers=2) as pool:
            a, b = list(pool.map(build, ['Racha Fortalaka', 'outro']))
        self.assertEqual(a, {'local_git_status', 'local_metricas'})
        self.assertEqual(b, {'local_metricas'})
        self.assertEqual(set(original._executor._tools), {'local_git_status', 'local_metricas'})


if __name__ == '__main__':
    unittest.main()
