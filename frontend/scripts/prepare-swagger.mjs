import { copyFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { join } from "node:path";

const root = fileURLToPath(new URL("../", import.meta.url));
const source = join(root, "node_modules/swagger-ui-dist");
const target = join(root, "public/docs-assets");
mkdirSync(target, {recursive: true});
for (const name of ["swagger-ui-bundle.js", "swagger-ui.css"]) {
  copyFileSync(join(source, name), join(target, name));
}
copyFileSync(join(source, "LICENSE"), join(target, "license.txt"));
