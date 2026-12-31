// Send the same request as first_call.py from Node.js and see which model answered.
//
//   npm install --no-save openai @azure/identity
//   node samples/foundry/first_call.mjs
//   node --env-file=.env samples/foundry/first_call.mjs --live --deployment model-router-cost
//
// Run these in the repository root with Node.js 22 or newer. The packages go into
// node_modules/, which Git ignores. Without --live, this starts offline_server.py with
// python3. It answers on your own machine, so nothing is billed. With --live, put your
// resource in .env and run `az login` first.

import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFileSync } from "node:fs";
import { parseArgs } from "node:util";

// --8<-- [start:js]
import { DefaultAzureCredential, getBearerTokenProvider } from "@azure/identity";
import { AzureOpenAI } from "openai";

function connectToAzure() {
  const scope = "https://cognitiveservices.azure.com/.default";
  return new AzureOpenAI({
    endpoint: process.env.AZURE_AI_FOUNDRY_ENDPOINT,
    apiVersion: "2024-10-21",
    azureADTokenProvider: getBearerTokenProvider(new DefaultAzureCredential(), scope),
    maxRetries: 0,
  });
}

async function ask(client, deployment, messages) {
  const response = await client.chat.completions.create({
    model: deployment,
    messages,
    max_completion_tokens: 8192,
  });
  console.log("requested:", deployment);
  console.log("answered: ", response.model);
  console.log("usage:    ", response.usage);
}
// --8<-- [end:js]

const { values: args } = parseArgs({
  options: {
    live: { type: "boolean" },
    deployment: {
      type: "string",
      default: process.env.AZURE_AI_FOUNDRY_MODEL_ROUTER || "model-router",
    },
  },
});

// One of the 24 coding tasks, the same one as in first_call.py.
const here = import.meta.dirname;
const lines = readFileSync(`${here}/../../benchmarks/original-coding/tasks.jsonl`, "utf8");
const tasks = lines.trim().split("\n").map((line) => JSON.parse(line));
const task = tasks.find(({ id }) => id === "span-gaps");
const messages = [
  { role: "system", content: task.system_prompt },
  { role: "user", content: task.user_prompt },
];

if (args.live) {
  if (!process.env.AZURE_AI_FOUNDRY_ENDPOINT) {
    throw new Error("Set AZURE_AI_FOUNDRY_ENDPOINT, or add --env-file=.env after node.");
  }
  console.log("Calling Azure. This request is billed.\n");
  await ask(connectToAzure(), args.deployment, messages);
} else {
  console.log("Offline replies. Nothing is sent to Azure (measured=false).\n");
  const server = spawn("python3", ["-u", `${here}/offline_server.py`, "--port", "0"], {
    stdio: ["ignore", "pipe", "inherit"],
  });
  const [line] = await once(server.stdout, "data"); // Listening on http://127.0.0.1:...
  const client = new AzureOpenAI({
    endpoint: line.toString().match(/http\S+/)[0],
    apiVersion: "2024-10-21",
    apiKey: "offline",
    maxRetries: 0,
  });
  try {
    await ask(client, args.deployment, messages);
  } finally {
    server.kill();
  }
}
