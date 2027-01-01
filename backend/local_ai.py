"""Local-only Ollama transport. No cloud credentials or fallback."""
import json, os, urllib.request
class Unavailable(Exception): pass
def is_local(entry):
    """Ollama lists cloud models next to local ones. They run on remote servers, so refuse them."""
    name=entry.get("name")
    if not isinstance(name,str) or ":" not in name:return False
    tag=name.rsplit(":",1)[1].lower()
    return tag!="cloud" and not tag.endswith("-cloud") and not entry.get("remote_host") and not entry.get("remote_model")
class LocalOnly:
    def __init__(self):
        self.url="http://ollama:11434" if os.getenv("AKA_OLLAMA_NETWORK")=="compose" else "http://127.0.0.1:11434"
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def request(self,path,body=None):
        try:
            req=urllib.request.Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"})
            with self.opener.open(req,timeout=120) as r:
                return json.loads(r.read(2_000_000))
        except (OSError,ValueError) as e: raise Unavailable("Local Ollama unavailable") from e
    def models(self):
        return [m["name"] for m in self.request("/api/tags").get("models",[]) if is_local(m)]
    def structured(self, instructions, data, schema, tokens):
        model = os.getenv("AKA_LOCAL_MODEL","")
        if not model or model not in self.models():
            raise Unavailable("Approved local model not installed")
        result = self.request("/api/chat", {
            "model": model, "stream": False, "format": schema,
            "messages": [{"role":"system","content":instructions},
                         {"role":"user","content":json.dumps(data,ensure_ascii=False)}],
            "options":{"temperature":0,"num_predict":tokens,"num_ctx":8192}})
        if result.get("done") is not True:
            raise Unavailable("Incomplete response")
        try:
            value = json.loads(result["message"]["content"])
        except (KeyError, TypeError, ValueError) as exc:
            raise Unavailable("Invalid response") from exc
        if not isinstance(value,dict):
            raise Unavailable("Invalid response")
        return value

    def generate(self,model,instructions,context):
        allowed=os.getenv("AKA_LOCAL_MODEL","")
        if not allowed or model!=allowed or model not in self.models(): raise Unavailable("Approved local model not installed")
        result=self.request("/api/chat",{"model":model,"stream":False,"messages":[{"role":"system","content":instructions},{"role":"user","content":context[-24000:]}],"options":{"num_predict":768,"num_ctx":8192}})
        if result.get("done") is not True or not result.get("message",{}).get("content"): raise Unavailable("Incomplete local output")
        return result["message"]["content"]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

