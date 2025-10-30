import os
import importlib
import importlib.util
import warnings
from typing import List, Generator
import traceback

AZURE_ENDPOINT = os.getenv('AZURE_OPENAI_ENDPOINT')
AZURE_KEY = os.getenv('AZURE_OPENAI_KEY')
CHAT_DEPLOY = os.getenv('AZURE_OPENAI_CHAT_DEPLOYMENT')
EMBED_DEPLOY = os.getenv('AZURE_OPENAI_EMBED_DEPLOYMENT')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
OPENAI_API_BASE = os.getenv('OPENAI_API_BASE')
OPENAI_MODEL = os.getenv('OPENAI_MODEL')


try:
    # Prefer community package (newer LangChain split)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        from langchain_community.chat_models import AzureChatOpenAI
        from langchain.schema import HumanMessage
    _has_langchain = True
except Exception:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            from langchain.chat_models import AzureChatOpenAI
            from langchain.schema import HumanMessage
        _has_langchain = True
    except Exception:
        _has_langchain = False

_has_azure_sdk = False
_has_openai = False

# helper to quickly check if a module is importable without importing it
def _has_module(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def _format_exception(e: Exception, redactions=()):
    """Return (name, message) for an exception with some helpful extracted info.
    Redact any strings found in `redactions` from the output message.
    """
    name = e.__class__.__name__
    # Prefer str(e) but fall back to repr
    try:
        msg = str(e) or repr(e)
    except Exception:
        msg = repr(e)

    # Try to capture common attributes from SDK exceptions
    try:
        # openai errors may have .status_code or .http_status
        status = getattr(e, 'status_code', None) or getattr(e, 'http_status', None)
        if status:
            msg = f"{msg} (status={status})"
    except Exception:
        pass

    try:
        # Some SDKs attach a nested error dict
        nested = getattr(e, 'error', None)
        if isinstance(nested, dict):
            nested_msg = nested.get('message') or nested.get('detail') or str(nested)
            if nested_msg:
                msg = f"{msg} | details: {nested_msg}"
    except Exception:
        pass

    # Redact any sensitive substrings
    for s in redactions:
        if s:
            msg = msg.replace(s, '[REDACTED]')

    # Trim long messages
    if len(msg) > 400:
        msg = msg[:400] + '...'
    # Special-case known SDK errors to provide actionable hints
    if 'APIRemovedInV1' in name:
        msg = f"{msg} -- The installed OpenAI SDK appears to be using a removed/legacy API (APIRemovedInV1).\nTry upgrading the 'openai' package or use the Azure REST fallback by installing 'requests' and configuring AZURE_OPENAI_* env vars."
    return name, msg


class LLMService:
    def __init__(self, temperature: float = 0.2):
        self.temperature = temperature
        self.client = None
        self.embedder = None
        self._mode = 'stub'
        self.azure_client = None

        if _has_langchain and AZURE_ENDPOINT and AZURE_KEY and CHAT_DEPLOY:
            try:
                # Configure AzureChatOpenAI via LangChain
                self.client = AzureChatOpenAI(deployment_name=CHAT_DEPLOY, temperature=temperature, openai_api_base=AZURE_ENDPOINT, openai_api_key=AZURE_KEY)
                self._mode = 'azure'
            except Exception:
                # If initialization fails, stay in stub mode
                self.client = None
                self._mode = 'stub'

        # Try to configure embeddings (LangChain OpenAIEmbeddings)
        if _has_langchain and EMBED_DEPLOY and AZURE_ENDPOINT and AZURE_KEY:
            try:
                from langchain.embeddings import OpenAIEmbeddings
                # The OpenAIEmbeddings accepts deployment and API settings for Azure
                self.embedder = OpenAIEmbeddings(deployment=EMBED_DEPLOY, openai_api_base=AZURE_ENDPOINT, openai_api_key=AZURE_KEY)
            except Exception:
                # ignore and keep embedder None
                self.embedder = None
        # If LangChain not available try to import azure SDK at runtime and configure client
        if not self.client and AZURE_ENDPOINT and AZURE_KEY and CHAT_DEPLOY:
            try:
                # Import dynamically to avoid static analysis errors when SDK isn't installed
                sdk_mod = importlib.import_module('azure.ai.openai')
                creds_mod = importlib.import_module('azure.core.credentials')
                OpenAIClient = getattr(sdk_mod, 'OpenAIClient', None)
                AzureKeyCredential = getattr(creds_mod, 'AzureKeyCredential', None)
                if OpenAIClient and AzureKeyCredential:
                    self.azure_client = OpenAIClient(AZURE_ENDPOINT, AzureKeyCredential(AZURE_KEY))
                    self._mode = 'azure_sdk'
                    globals()['_has_azure_sdk'] = True
                else:
                    self.azure_client = None
            except Exception:
                self.azure_client = None

        # Try native OpenAI python SDK if provided via env
        if not self.client and OPENAI_API_KEY:
            try:
                openai = importlib.import_module('openai')
                # configure
                openai.api_key = OPENAI_API_KEY
                if OPENAI_API_BASE:
                    openai.api_base = OPENAI_API_BASE
                self.openai_client = openai
                # capture version if available for diagnostics
                try:
                    self.openai_client_version = getattr(openai, '__version__', None)
                except Exception:
                    self.openai_client_version = None
                self._mode = 'openai'
                globals()['_has_openai'] = True
            except Exception:
                self.openai_client = None

        # Fallback: if azure envs are present but azure SDK missing, try to use
        # the OpenAI python package configured for Azure (many users install
        # openai but not azure.ai.openai). This configures the openai client to
        # use Azure endpoint/key if available.
        if not getattr(self, 'openai_client', None) and AZURE_ENDPOINT and AZURE_KEY and _has_module('openai'):
            try:
                openai = importlib.import_module('openai')
                # configure for Azure OpenAI usage via OpenAI SDK
                openai.api_type = os.getenv('OPENAI_API_TYPE', 'azure')
                openai.api_key = AZURE_KEY
                openai.api_base = AZURE_ENDPOINT
                # optionally let OPENAI_API_VERSION be used by user; otherwise leave default
                if os.getenv('OPENAI_API_VERSION'):
                    openai.api_version = os.getenv('OPENAI_API_VERSION')
                self.openai_client = openai
                self._mode = 'openai'
                globals()['_has_openai'] = True
            except Exception:
                # leave openai_client unset
                pass

    def chat(self, messages: List[dict]) -> Generator[str, None, None]:
        """Return a generator that yields response chunks (strings).
        messages: list of {'role':..., 'content': ...}
        """
        if self._mode == 'azure' and self.client:
            try:
                # Convert to LangChain messages; include only content here for simple chat
                lc_msgs = [HumanMessage(content=m['content']) for m in messages if m.get('role') == 'user']
                resp = self.client.generate([lc_msgs])
                # Extract text from response
                text = ''
                try:
                    text = resp.generations[0][0].text
                except Exception:
                    # fallback if structure differs
                    text = str(resp)
                # Yield in small chunks for streaming semantics
                for i in range(0, len(text), 200):
                    yield text[i:i+200]
            except Exception as e:
                # Surface a concise error message (do not leak secrets)
                name, msg = _format_exception(e, redactions=(AZURE_KEY or '', AZURE_ENDPOINT or '', CHAT_DEPLOY or ''))
                yield f"__ERROR__:{name}:{msg}"
        elif self._mode == 'azure_sdk' and getattr(self, 'azure_client', None):
            # Use azure.ai.openai OpenAIClient to stream chat completions
            try:
                # build messages in Azure SDK format
                sdk_messages = []
                for m in messages:
                    role = m.get('role', 'user')
                    content = m.get('content', '')
                    sdk_messages.append({'role': role, 'content': content})

                response_stream = self.azure_client.get_chat_completions(CHAT_DEPLOY, messages=sdk_messages, temperature=self.temperature, stream=True)
                # response_stream yields ChatCompletions or deltas depending on SDK; iterate and extract content
                for chunk in response_stream:
                    # each chunk may have choices with delta content
                    for choice in getattr(chunk, 'choices', []):
                        delta = getattr(choice, 'delta', None)
                        if delta and hasattr(delta, 'get'):
                            content = delta.get('content')
                            if content:
                                yield content
                        else:
                            # older SDKs may provide message content directly
                            msg = getattr(choice, 'message', None)
                            if msg and hasattr(msg, 'content'):
                                yield msg.content
            except Exception as e:
                name, msg = _format_exception(e, redactions=(AZURE_KEY or '', AZURE_ENDPOINT or '', CHAT_DEPLOY or ''))
                yield f"__ERROR__:{name}:{msg}"
        elif self._mode == 'openai' and getattr(self, 'openai_client', None):
            try:
                # Build messages for OpenAI SDK
                sdk_msgs = [{'role': m.get('role', 'user'), 'content': m.get('content', '')} for m in messages]
                model = OPENAI_MODEL or os.getenv('OPENAI_MODEL') or 'gpt-3.5-turbo'
                # Some OpenAI SDK versions removed the previous streaming API
                # and may raise APIRemovedInV1 or similar. Attempt streaming; on
                # failure try the Azure REST fallback (non-streaming) if available,
                # otherwise surface a helpful error to the caller.
                try:
                    stream = self.openai_client.ChatCompletion.create(model=model, messages=sdk_msgs, temperature=self.temperature, stream=True)
                    for chunk in stream:
                        # chunk is a dict-like with choices
                        for choice in chunk.get('choices', []):
                            delta = choice.get('delta', {})
                            # new SDK may provide 'delta' with 'content'
                            if isinstance(delta, dict):
                                content = delta.get('content')
                                if content:
                                    yield content
                            else:
                                # older chunk shape
                                text = choice.get('text')
                                if text:
                                    yield text
                except Exception as e_stream:
                    # If the exception indicates the SDK removed the API, try REST
                    name, msg = _format_exception(e_stream, redactions=(OPENAI_API_KEY or '', OPENAI_API_BASE or '', OPENAI_MODEL or ''))
                    if 'APIRemovedInV1' in name or 'APIRemovedInV1' in msg:
                        # attempt Azure REST fallback if possible
                        if AZURE_ENDPOINT and AZURE_KEY and CHAT_DEPLOY and _has_module('requests'):
                            try:
                                import requests
                                sdk_messages = [{'role': m.get('role', 'user'), 'content': m.get('content', '')} for m in messages]
                                url = AZURE_ENDPOINT.rstrip('/') + f"/openai/deployments/{CHAT_DEPLOY}/chat/completions?api-version=2023-10-01-preview"
                                payload = {'messages': sdk_messages, 'temperature': self.temperature}
                                headers = {'api-key': AZURE_KEY, 'Content-Type': 'application/json'}
                                r = requests.post(url, json=payload, headers=headers, timeout=30)
                                if not r.ok:
                                    yield f"__ERROR__:HTTP{r.status_code}:Azure request failed: {r.text[:200]}"
                                    return
                                data = r.json()
                                try:
                                    text = data['choices'][0].get('message', {}).get('content') or data['choices'][0].get('text') or str(data)
                                except Exception:
                                    text = str(data)
                                for i in range(0, len(text), 200):
                                    yield text[i:i+200]
                                return
                            except Exception as e_rest:
                                name2, msg2 = _format_exception(e_rest, redactions=(AZURE_KEY or '', AZURE_ENDPOINT or '', CHAT_DEPLOY or ''))
                                yield f"__ERROR__:{name2}:{msg2}"
                                return
                    # not a recoverable legacy API error, surface formatted exception
                    yield f"__ERROR__:{name}:{msg}"
            except Exception as e:
                name, msg = _format_exception(e, redactions=(OPENAI_API_KEY or '', OPENAI_API_BASE or '', OPENAI_MODEL or ''))
                yield f"__ERROR__:{name}:{msg}"
            return
        # Fallback: If Azure envs are present but SDKs/packages missing, try a direct REST call
        # to the Azure OpenAI REST endpoint using requests (non-streaming). This allows
        # using real model responses without requiring azure.ai.openai or openai packages.
        if AZURE_ENDPOINT and AZURE_KEY and CHAT_DEPLOY and _has_module('requests'):
            try:
                import requests
                sdk_messages = [{'role': m.get('role', 'user'), 'content': m.get('content', '')} for m in messages]
                url = AZURE_ENDPOINT.rstrip('/') + f"/openai/deployments/{CHAT_DEPLOY}/chat/completions?api-version=2023-10-01-preview"
                payload = {'messages': sdk_messages, 'temperature': self.temperature}
                headers = {'api-key': AZURE_KEY, 'Content-Type': 'application/json'}
                r = requests.post(url, json=payload, headers=headers, timeout=30)
                if not r.ok:
                    yield f"__ERROR__:HTTP{r.status_code}:Azure request failed: {r.text[:200]}"
                    return
                data = r.json()
                # Extract the returned text (Azure's response usually nests message content)
                try:
                    text = data['choices'][0].get('message', {}).get('content') or data['choices'][0].get('text') or str(data)
                except Exception:
                    text = str(data)
                for i in range(0, len(text), 200):
                    yield text[i:i+200]
                return
            except Exception as e:
                name, msg = _format_exception(e, redactions=(AZURE_KEY or '', AZURE_ENDPOINT or '', CHAT_DEPLOY or ''))
                yield f"__ERROR__:{name}:{msg}"
                return
        else:
            # No provider configured — surface an explicit error so frontend
            # shows a helpful message instead of a silent stub.
            msg = (
                "No LLM provider configured. "
                "Set OPENAI_API_KEY or AZURE_OPENAI_KEY and related env vars."
            )
            yield f"__ERROR__:NoProvider:{msg}"

    def embed(self, texts: List[str]) -> List[List[float]]:
        if self.embedder:
            try:
                # LangChain embedder usually exposes embed_documents
                if hasattr(self.embedder, 'embed_documents'):
                    return self.embedder.embed_documents(texts)
                if hasattr(self.embedder, 'embed_query'):
                    return [self.embedder.embed_query(t) for t in texts]
            except Exception:
                pass
        # fallback: zero vectors
        return [[0.0] * 1536 for _ in texts]
