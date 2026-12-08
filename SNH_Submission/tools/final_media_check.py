import base64,json,sys
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
E=ROOT/"evidence"/"final"
def main(wav):
    import skimage
    image=Path(skimage.__file__).parent/"data"/"chelsea.png"
    evidence=E/"media-integration.json"
    results=json.loads(evidence.read_text(encoding="utf-8")) if evidence.exists() else {}
    with httpx.Client(timeout=165,trust_env=False) as c:
        for path,mime,prompt in [(image,"image/png","What is the main animal in this image?"),(wav,"audio/wav","What did the speaker say?")]:
            if results.get(mime,{}).get("termination")=="accepted":
                continue
            response=c.post("http://127.0.0.1:8511/api/v4/execute",json={
                "prompt":prompt,"attachments":[{"filename":path.name,"media_type":mime,"size_bytes":path.stat().st_size}],
                "media_base64":base64.b64encode(path.read_bytes()).decode()})
            results[mime]=response.raise_for_status().json()
            print(mime,results[mime]["termination"],results[mime]["media"],flush=True)
        for route in ("/health","/docs","/v3/models","/v4/registry"):
            assert c.get("http://127.0.0.1:8011"+route).status_code==200
    evidence.write_text(json.dumps(results,indent=2),encoding="utf-8")
if __name__=="__main__":main(Path(sys.argv[1]))
