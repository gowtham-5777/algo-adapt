export function registerAlgoAdaptMonacoThemes(monaco) {
  for (const [name, base, t, c] of [
    [
      "algoadapt-warm-paper",
      "vs",
      ["B84323", "2F6F4E", "2A6F97", "8A5A2B", "9A3412", "8C8275", "5C544B"],
      ["#FAF8F5", "#1E1B18", "#E2DDD2", "#D95D39", "#F2EDE4", "#CFC8B8"],
    ],
    [
      "algoadapt-roasted-espresso",
      "vs-dark",
      ["F08A65", "86C79A", "6EC1E4", "E5B567", "E09F7D", "A3988B", "A89F91"],
      ["#211D19", "#F3EFE6", "#332D27", "#E86F4A", "#2A2520", "#473F37"],
    ],
  ])
    monaco.editor.defineTheme(name, {
      base,
      inherit: true,
      rules: [
        "keyword",
        "string",
        "entity.name.function",
        "type",
        "number",
        "comment",
        "operator",
      ].map((token, i) => ({
        token,
        foreground: t[i],
        ...(token === "comment" ? { fontStyle: "italic" } : {}),
      })),
      colors: {
        "editor.background": c[0],
        "editor.foreground": c[1],
        "editorGutter.background": c[0],
        "editorLineNumber.foreground": "#" + t[5],
        "editorCursor.foreground": c[3],
        "editor.selectionBackground": c[3] + "30",
        "editor.inactiveSelectionBackground": c[5] + "66",
        "editor.lineHighlightBackground": c[4],
        "editorWidget.border": c[2],
        "editorIndentGuide.background1": c[2],
      },
    });
}
