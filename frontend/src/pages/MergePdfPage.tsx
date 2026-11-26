import { ToolPage } from "../components/ToolPage";
import { tools } from "../tools";

export function MergePdfPage() {
  return (
    <ToolPage
      tool={tools.merge}
      getOptions={({ files }) => ({
        rotations: files.map(({ rotation }) => rotation),
      })}
    />
  );
}
