from pathlib import Path
import sys
import tempfile
import unittest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pipeline import index


class StdioTests(unittest.IsolatedAsyncioTestCase):
    script = "server.py"
    async def test_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows=((i,'search','east',100+i%11,0) for i in range(500))
            index(rows,Path(tmp)/'trace.sqlite')
            options=StdioServerParameters(command=sys.executable, args=[str(Path(self.script).resolve())],cwd=tmp)
            async with stdio_client(options) as (reader,writer):
                async with ClientSession(reader,writer) as client:
                    await client.initialize()
                    tools=(await client.list_tools()).tools
                    self.assertEqual({t.name for t in tools},{'list_alerts','window_history','investigate_alert'})
                    self.assertTrue(all(t.annotations.readOnlyHint for t in tools))
                    key={'service':'search','region':'east','minute':490}
                    for name in ['window_history','investigate_alert','list_alerts']:
                        response=await client.call_tool(name,{} if name=='list_alerts' else key)
                        self.assertFalse(response.isError)
                    self.assertTrue((await client.call_tool('list_alerts',{'limit':51})).isError)


@unittest.skipUnless(Path('TraceHarbor.pyz').exists(), 'Run python bundle.py first')
class BundleTests(StdioTests):
    script = 'TraceHarbor.pyz'
