// Publish the dependency-free module unchanged alongside the Lit bundle.
import { copyFileSync } from "node:fs";
copyFileSync(
  new URL("../src/ha-eco-analytics.mjs", import.meta.url),
  new URL("../../custom_components/electricity_lens/frontend/ha-eco-analytics.js", import.meta.url),
);
