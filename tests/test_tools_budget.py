from unittest import IsolatedAsyncioTestCase
from bellbudget.tools import server, baseline


class ToolTests(IsolatedAsyncioTestCase):
    async def test_read_only(self):
        tools = await server.list_tools()
        self.assertEqual(
            {t.name for t in tools}, {"describe_streams", "baseline", "review_budget"}
        )
        for tool in tools:
            self.assertTrue(tool.annotations.readOnlyHint)
            self.assertFalse(tool.annotations.openWorldHint)
        with self.assertRaises(ValueError):
            baseline("unknown")
