"""Cria uma execução isolada do agente existente, com ferramentas restritas."""
from copy import copy

from openjarvis.agents.loop_guard import LoopGuard
from openjarvis.agents.orchestrator import OrchestratorAgent
from openjarvis.tools._stubs import ToolExecutor

_COMMON = {'local_metricas'}
_PROJECT = {'local_git_status', 'local_git_historico', 'local_documentacao_projeto', 'local_pendencias_projeto'}
_MANUAL = {'local_codex_preparar', 'local_codex_prompt', 'local_codex_resultado', 'local_codex_listar', 'local_codex_status'}


def scoped_agent(agent, project):
    """Use a política original em uma cópia por pedido, sem compartilhar executor."""
    if type(agent) is not OrchestratorAgent or type(agent._executor) is not ToolExecutor:
        raise ValueError('Agente não suportado para escopo isolado')
    is_fortalaka = project.casefold() in ('racha fortalaka', 'fortalaka')
    allowed = _COMMON | (_PROJECT | _MANUAL if is_fortalaka else set())
    tools = [tool for tool in agent._tools if tool.spec.name in allowed]
    previous = agent._before_tool_call

    def check(name, args):
        if name not in allowed:
            return False
        if name in _PROJECT | {'local_codex_preparar'}:
            value = args.get('projeto')
            if not isinstance(value, str) or value.strip().casefold() not in ('racha fortalaka', 'fortalaka'):
                return False
        return previous(name, args) is True if previous is not None else True

    original = agent._executor
    result = copy(agent)
    result._tools = tools
    result._executor = ToolExecutor(tools, bus=original._bus, interactive=original._interactive,
                                    confirm_callback=original._confirm_callback,
                                    default_timeout=original._default_timeout,
                                    capability_policy=original._capability_policy,
                                    agent_id=original._agent_id,
                                    boundary_guard=original._boundary_guard,
                                    rate_limiter=original._rate_limiter)
    result._executor._injection_scanner = original._injection_scanner
    result._before_tool_call = check
    if agent._loop_guard is not None:
        result._loop_guard = LoopGuard(agent._loop_guard._config, bus=agent._loop_guard._bus)
    return result
