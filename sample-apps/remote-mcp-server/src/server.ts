// A remote MCP server over streamable HTTP. Needs a public HTTPS URL.
import express from "express";
const app = express();
app.use(express.json());
app.post("/mcp", (_req, res) => {
  res.json({ note: "MCP transport goes here" });
});
app.listen(Number(process.env.PORT ?? 3000));
