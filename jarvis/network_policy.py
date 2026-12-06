"""Verificações conservadoras para chamadas ao Ollama em loopback."""


def loopback_proxy_safe(env):
    proxy_keys = ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy')
    exclusions = {item.strip().lower() for item in (env.get('NO_PROXY') or env.get('no_proxy') or '').split(',')}
    return not any(env.get(key) for key in proxy_keys) or bool(exclusions.intersection({'127.0.0.1', '*'}))
