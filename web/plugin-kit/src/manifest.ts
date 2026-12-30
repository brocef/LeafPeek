// The manifest: the comment with which a plugin's file begins (docs/plugins.md, "With the kit").

/** The text of the manifest, or null where the file does not begin with one. LeafPeek alone checks what it says, before any of the plugin's code runs. */
export function manifestOf(file: string): string | null {
  // An editor may have put an invisible sign first, or empty lines
  return /^\uFEFF?\s*\/\*[ \t]*leafpeek-plugin[ \t]*\r?\n([\s\S]*?)\*\//.exec(file)?.[1] ?? null;
}
