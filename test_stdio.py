import json
import asyncio
import os
import sys
import tempfile
from pathlib import Path
import trimesh
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test():
    cfg = StdioServerParameters(command=sys.executable, env={k:os.environ[k] for k in ("TEMP","TMP","LOCALAPPDATA","APPDATA") if k in os.environ}, args=[str(Path(__file__).with_name("server.py"))])
    async with stdio_client(cfg) as (r,w), ClientSession(r,w) as client:
        await client.initialize()
        names = {t.name for t in (await client.list_tools()).tools}
        assert names == {"status","open_stl","inspect_stl","prepare_resin","slice_resin"}
        print(names)
        with tempfile.TemporaryDirectory() as home:
            path = Path(home)/"cube test.stl"
            trimesh.creation.box([15,12,10]).export(path)
            args = {"path":str(path)}
            for name in ("status","inspect_stl","prepare_resin"):
                res = await client.call_tool(name, {} if name=="status" else args)
                print(res.content[0].text)
                assert not res.isError
            if "--slice" in sys.argv:
                sample = json.loads(Path(__file__).with_name("demo.json").read_text())
                part = str(next(Path(home).glob("*_supported_*.stl")))
                async def run_slice(**opts):
                    result = await client.call_tool("slice_resin", dict(path=part, **opts))
                    print(result.content[0].text)
                    return result

                assert (await run_slice(profile=dict(sample["profile"], width_mm=1))).isError
                result = await run_slice(profile=sample["profile"])
                assert not result.isError
                sl1 = json.loads(result.content[0].text)
                assert Path(sl1["path"]).is_file() and sl1["layers"] > 10
                for version in (3, 4):
                    sample["ctb"]["version"] = version
                    result = await run_slice(**sample)
                    assert not result.isError
                    ctb = json.loads(result.content[0].text)
                    assert Path(ctb["path"]).is_file() and ctb["layers"] == sl1["layers"]
                    assert ctb["ctb_verified"]["Version"] == version
            assert len(list(Path(home).glob("*.stl"))) == 2
            assert (await client.call_tool("prepare_resin",dict(args,build_mm=[1,1,1]))).isError
            assert (await client.call_tool("open_stl",{"path":__file__})).isError

if __name__ == "__main__":
    asyncio.run(test())
