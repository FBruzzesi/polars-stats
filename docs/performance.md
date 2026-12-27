---
icon: lucide/gauge
description: >-
  Benchmark timings of polars-stats against scipy.stats for the same distribution methods on one machine, with scalar
  and column-valued parameters.
# The per-cell tables need the full page width.
hide:
  - navigation
  - toc
---

# Performance

How long polars-stats takes against `scipy.stats` for the same work, on one machine. Everything between here and the
end of the page is generated from a benchmark run by
[`tools/benchmarks/publish.py`](https://github.com/FBruzzesi/polars-stats/tree/main/tools/benchmarks), which also
writes the per-cell numbers to `docs/assets/benchmarks/results.csv`.

<!-- The tables below are great-tables HTML, inlined so they stay searchable. -->
<!-- rumdl-disable MD033 -->
<!-- benchmark-summary:start -->

Measured with [`tools/benchmarks`](https://github.com/FBruzzesi/polars-stats/tree/main/tools/benchmarks) as the median
of 2 benchmark runs on Apple M5 (10 cores, 24 GiB RAM, polars on 10 threads), with CPython 3.14.10, polars-stats 0.5.0
(release build), polars 2.2.0, NumPy 2.5.5 and SciPy 1.18.1.

<div id="speedup-summary" style="padding-left:0px;padding-right:0px;padding-top:10px;padding-bottom:10px;overflow-x:auto;overflow-y:auto;width:auto;height:auto;">
<style>
#speedup-summary table {
          font-family: var(--gt-font-family, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Helvetica Neue', 'Fira Sans', 'Droid Sans', Arial, sans-serif);
          -webkit-font-smoothing: antialiased;
          -moz-osx-font-smoothing: grayscale;
        }
#speedup-summary {
  --_gt-background: var(--gt-table-background-color, var(--gt-color-background, #FFFFFF));
  --_gt-border: var(--gt-color-border, #D3D3D3);
  --_gt-border-strong: var(--gt-color-border-strong, #A8A8A8);
  --_gt-stripe: var(--gt-color-stripe, #F4F4F4);
  --_gt-text-dark: var(--gt-table-font-color, var(--gt-color-foreground, #333333));
  --_gt-text-light: var(--gt-table-font-color-light, #FFFFFF);
  --_gt-font-color-table: var(--_gt-text-dark);
  --_gt-font-color-heading: var(--_gt-text-dark);
  --_gt-font-color-column-labels: var(--_gt-text-dark);
  --_gt-font-color-row-group: var(--_gt-text-dark);
  --_gt-font-color-stub: var(--_gt-text-dark);
  --_gt-font-color-stub-row-group: var(--_gt-text-dark);
  --_gt-font-color-summary-row: var(--_gt-text-dark);
  --_gt-font-color-grand-summary-row: var(--_gt-text-dark);
  --_gt-font-color-footnotes: var(--_gt-text-dark);
  --_gt-font-color-source-notes: var(--_gt-text-dark);
  --_gt-font-color-row-striping: var(--_gt-text-dark);
}
@supports (color: light-dark(#000, #fff)) {
  #speedup-summary {
    --_gt-background: light-dark(var(--gt-table-background-color, var(--gt-color-background, #FFFFFF)), var(--gt-table-background-color, var(--gt-color-background, #1E1E1E)));
    --_gt-border: light-dark(var(--gt-color-border, #D3D3D3), var(--gt-color-border, #4A4A4A));
    --_gt-border-strong: light-dark(var(--gt-color-border-strong, #A8A8A8), var(--gt-color-border-strong, #6E6E6E));
    --_gt-stripe: light-dark(var(--gt-color-stripe, #F4F4F4), var(--gt-color-stripe, #2A2A2A));
    --_gt-text-dark: light-dark(var(--gt-table-font-color, var(--gt-color-foreground, #333333)), var(--gt-table-font-color, #333333));
    --_gt-text-light: light-dark(var(--gt-table-font-color-light, #FFFFFF), var(--gt-table-font-color-light, var(--gt-color-foreground, #E0E0E0)));
    --_gt-font-color-table: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-heading: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-column-labels: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-row-group: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-stub: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-stub-row-group: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-summary-row: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-grand-summary-row: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-footnotes: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-source-notes: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-row-striping: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
  }
}
@layer {
  body[data-jp-theme-light="false"] #speedup-summary,
  body.vscode-dark #speedup-summary,
  body.vscode-high-contrast:not(.vscode-high-contrast-light) #speedup-summary,
  body.quarto-dark #speedup-summary,
  [data-bs-theme="dark"] #speedup-summary,
  body.dark-theme[data-theme="dark"] #speedup-summary {
    color-scheme: dark;
  }
  body[data-jp-theme-light="true"] #speedup-summary,
  body.vscode-light #speedup-summary,
  body.vscode-high-contrast-light #speedup-summary,
  body.quarto-light #speedup-summary,
  [data-bs-theme="light"] #speedup-summary,
  body.light-theme[data-theme="light"] #speedup-summary {
    color-scheme: light;
  }
}
@scope (body[data-jp-theme-light="false"], body.vscode-dark, body.vscode-high-contrast:not(.vscode-high-contrast-light), body.quarto-dark, [data-bs-theme="dark"], body.dark-theme[data-theme="dark"]) {
  #speedup-summary {
    color-scheme: dark;
  }
}
@scope (body[data-jp-theme-light="true"], body.vscode-light, body.vscode-high-contrast-light, body.quarto-light, [data-bs-theme="light"], body.light-theme[data-theme="light"]) {
  #speedup-summary {
    color-scheme: light;
  }
}
#speedup-summary thead, #speedup-summary tbody, #speedup-summary tfoot, #speedup-summary tr, #speedup-summary td, #speedup-summary th { border-style: none; }
#speedup-summary tr { background-color: transparent; }
#speedup-summary p { margin: 0; padding: 0; }
 #speedup-summary .gt_table { display: table; border-collapse: collapse; line-height: normal; margin-left: var(--gt-table-margin-left, auto); margin-right: var(--gt-table-margin-right, auto); color: var(--_gt-font-color-table); font-size: var(--gt-table-font-size, var(--gt-font-size, 16px)); font-weight: var(--gt-table-font-weight, normal); font-style: var(--gt-table-font-style, normal); background-color: var(--_gt-background); width: var(--gt-table-width, auto); border-top-style: var(--gt-table-border-top-style, solid); border-top-width: var(--gt-table-border-top-width, 2px); border-top-color: var(--gt-table-border-top-color, var(--_gt-border-strong)); border-right-style: var(--gt-table-border-right-style, none); border-right-width: var(--gt-table-border-right-width, 2px); border-right-color: var(--gt-table-border-right-color, var(--_gt-border)); border-bottom-style: var(--gt-table-border-bottom-style, solid); border-bottom-width: var(--gt-table-border-bottom-width, 2px); border-bottom-color: var(--gt-table-border-bottom-color, var(--_gt-border-strong)); border-left-style: var(--gt-table-border-left-style, none); border-left-width: var(--gt-table-border-left-width, 2px); border-left-color: var(--gt-table-border-left-color, var(--_gt-border)); }
 #speedup-summary .gt_caption { padding-top: 4px; padding-bottom: 4px; }
 #speedup-summary .gt_title { color: var(--_gt-font-color-heading); font-size: var(--gt-heading-title-font-size, 125%); font-weight: var(--gt-heading-title-font-weight, initial); padding-top: var(--gt-heading-padding, 4px); padding-bottom: var(--gt-heading-padding, 4px); padding-left: var(--gt-heading-padding-horizontal, 5px); padding-right: var(--gt-heading-padding-horizontal, 5px); border-bottom-color: var(--_gt-background); border-bottom-width: 0; }
 #speedup-summary .gt_subtitle { color: var(--_gt-font-color-heading); font-size: var(--gt-heading-subtitle-font-size, 85%); font-weight: var(--gt-heading-subtitle-font-weight, initial); padding-top: calc(var(--gt-heading-padding, 4px) - 1px); padding-bottom: calc(var(--gt-heading-padding, 4px) + 1px); padding-left: var(--gt-heading-padding-horizontal, 5px); padding-right: var(--gt-heading-padding-horizontal, 5px); border-top-color: var(--_gt-background); border-top-width: 0; }
 #speedup-summary .gt_heading { background-color: var(--gt-heading-background-color, var(--_gt-background)); text-align: var(--gt-heading-align, center); border-bottom-color: var(--_gt-background); border-left-style: var(--gt-heading-border-lr-style, none); border-left-width: var(--gt-heading-border-lr-width, 1px); border-left-color: var(--gt-heading-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-heading-border-lr-style, none); border-right-width: var(--gt-heading-border-lr-width, 1px); border-right-color: var(--gt-heading-border-lr-color, var(--_gt-border)); }
 #speedup-summary .gt_bottom_border { border-bottom-style: var(--gt-heading-border-bottom-style, solid); border-bottom-width: var(--gt-heading-border-bottom-width, 2px); border-bottom-color: var(--gt-heading-border-bottom-color, var(--_gt-border)); }
 #speedup-summary .gt_col_headings { border-top-style: var(--gt-column-labels-border-top-style, solid); border-top-width: var(--gt-column-labels-border-top-width, 2px); border-top-color: var(--gt-column-labels-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-column-labels-border-bottom-style, solid); border-bottom-width: var(--gt-column-labels-border-bottom-width, 2px); border-bottom-color: var(--gt-column-labels-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-column-labels-border-lr-style, none); border-left-width: var(--gt-column-labels-border-lr-width, 1px); border-left-color: var(--gt-column-labels-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-column-labels-border-lr-style, none); border-right-width: var(--gt-column-labels-border-lr-width, 1px); border-right-color: var(--gt-column-labels-border-lr-color, var(--_gt-border)); }
 #speedup-summary .gt_col_heading { color: var(--_gt-font-color-column-labels); background-color: var(--gt-column-labels-background-color, var(--_gt-background)); font-size: var(--gt-column-labels-font-size, 100%); font-weight: var(--gt-column-labels-font-weight, normal); text-transform: var(--gt-column-labels-text-transform, inherit); border-left-style: var(--gt-column-labels-vlines-style, none); border-left-width: var(--gt-column-labels-vlines-width, 1px); border-left-color: var(--gt-column-labels-vlines-color, var(--_gt-border)); border-right-style: var(--gt-column-labels-vlines-style, none); border-right-width: var(--gt-column-labels-vlines-width, 1px); border-right-color: var(--gt-column-labels-vlines-color, var(--_gt-border)); vertical-align: bottom; padding-top: var(--gt-column-labels-padding, 5px); padding-bottom: calc(var(--gt-column-labels-padding, 5px) + 1px); padding-left: var(--gt-column-labels-padding-horizontal, 5px); padding-right: var(--gt-column-labels-padding-horizontal, 5px); overflow-x: hidden; }
 #speedup-summary .gt_column_spanner_outer { color: var(--_gt-font-color-column-labels); background-color: var(--gt-column-labels-background-color, var(--_gt-background)); font-size: var(--gt-column-labels-font-size, 100%); font-weight: var(--gt-column-labels-font-weight, normal); text-transform: var(--gt-column-labels-text-transform, inherit); padding-top: 0; padding-bottom: 0; padding-left: 4px; padding-right: 4px; }
 #speedup-summary .gt_column_spanner_outer:first-child { padding-left: 0; }
 #speedup-summary .gt_column_spanner_outer:last-child { padding-right: 0; }
 #speedup-summary .gt_column_spanner { border-bottom-style: var(--gt-column-labels-border-bottom-style, solid); border-bottom-width: var(--gt-column-labels-border-bottom-width, 2px); border-bottom-color: var(--gt-column-labels-border-bottom-color, var(--_gt-border)); vertical-align: bottom; padding-top: var(--gt-column-labels-padding, 5px); padding-bottom: var(--gt-column-labels-padding, 5px); overflow-x: hidden; display: inline-block; width: 100%; }
 #speedup-summary .gt_spanner_row { border-bottom-style: hidden; }
 #speedup-summary .gt_group_heading { padding-top: var(--gt-row-group-padding, 8px); padding-bottom: var(--gt-row-group-padding, 8px); padding-left: var(--gt-row-group-padding-horizontal, 5px); padding-right: var(--gt-row-group-padding-horizontal, 5px); color: var(--_gt-font-color-row-group); background-color: var(--gt-row-group-background-color, var(--_gt-background)); font-size: var(--gt-row-group-font-size, 100%); font-weight: var(--gt-row-group-font-weight, initial); text-transform: var(--gt-row-group-text-transform, inherit); border-top-style: var(--gt-row-group-border-top-style, solid); border-top-width: var(--gt-row-group-border-top-width, 2px); border-top-color: var(--gt-row-group-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-row-group-border-bottom-style, solid); border-bottom-width: var(--gt-row-group-border-bottom-width, 2px); border-bottom-color: var(--gt-row-group-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-row-group-border-left-style, none); border-left-width: var(--gt-row-group-border-left-width, 1px); border-left-color: var(--gt-row-group-border-left-color, var(--_gt-border)); border-right-style: var(--gt-row-group-border-right-style, none); border-right-width: var(--gt-row-group-border-right-width, 1px); border-right-color: var(--gt-row-group-border-right-color, var(--_gt-border)); vertical-align: middle; text-align: left; }
 #speedup-summary .gt_empty_group_heading { padding: 0.5px; color: var(--_gt-font-color-row-group); background-color: var(--gt-row-group-background-color, var(--_gt-background)); font-size: var(--gt-row-group-font-size, 100%); font-weight: var(--gt-row-group-font-weight, initial); border-top-style: var(--gt-row-group-border-top-style, solid); border-top-width: var(--gt-row-group-border-top-width, 2px); border-top-color: var(--gt-row-group-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-row-group-border-bottom-style, solid); border-bottom-width: var(--gt-row-group-border-bottom-width, 2px); border-bottom-color: var(--gt-row-group-border-bottom-color, var(--_gt-border)); vertical-align: middle; }
 #speedup-summary .gt_from_md> :first-child { margin-top: 0; }
 #speedup-summary .gt_from_md> :last-child { margin-bottom: 0; }
 #speedup-summary .gt_row { padding-top: var(--gt-data-row-padding, 8px); padding-bottom: var(--gt-data-row-padding, 8px); padding-left: var(--gt-data-row-padding-horizontal, 5px); padding-right: var(--gt-data-row-padding-horizontal, 5px); margin: 10px; border-top-style: var(--gt-table-body-hlines-style, solid); border-top-width: var(--gt-table-body-hlines-width, 1px); border-top-color: var(--gt-table-body-hlines-color, var(--_gt-border)); border-left-style: var(--gt-table-body-vlines-style, none); border-left-width: var(--gt-table-body-vlines-width, 1px); border-left-color: var(--gt-table-body-vlines-color, var(--_gt-border)); border-right-style: var(--gt-table-body-vlines-style, none); border-right-width: var(--gt-table-body-vlines-width, 1px); border-right-color: var(--gt-table-body-vlines-color, var(--_gt-border)); vertical-align: middle; overflow-x: hidden; }
 #speedup-summary .gt_stub { color: var(--_gt-font-color-stub); background-color: var(--gt-stub-background-color, var(--_gt-background)); font-size: var(--gt-stub-font-size, 100%); font-weight: var(--gt-stub-font-weight, initial); text-transform: var(--gt-stub-text-transform, inherit); border-right-style: var(--gt-stub-border-style, solid); border-right-width: var(--gt-stub-border-width, 2px); border-right-color: var(--gt-stub-border-color, var(--_gt-border)); padding-left: var(--gt-data-row-padding-horizontal, 5px); padding-right: var(--gt-data-row-padding-horizontal, 5px); }
 #speedup-summary .gt_indent_1 { text-indent: var(--gt-stub-indent-length, 5px); }
 #speedup-summary .gt_indent_2 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 2); }
 #speedup-summary .gt_indent_3 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 3); }
 #speedup-summary .gt_indent_4 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 4); }
 #speedup-summary .gt_indent_5 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 5); }
 #speedup-summary .gt_stub_row_group { color: var(--_gt-font-color-stub-row-group); background-color: var(--gt-stub-row-group-background-color, var(--_gt-background)); font-size: var(--gt-stub-row-group-font-size, 100%); font-weight: var(--gt-stub-row-group-font-weight, initial); text-transform: var(--gt-stub-row-group-text-transform, inherit); border-right-style: var(--gt-stub-row-group-border-style, solid); border-right-width: var(--gt-stub-row-group-border-width, 2px); border-right-color: var(--gt-stub-row-group-border-color, var(--_gt-border)); padding-left: var(--gt-row-group-padding-horizontal, 5px); padding-right: var(--gt-row-group-padding-horizontal, 5px); vertical-align: top; }
 #speedup-summary .gt_row_group_first td { border-top-width: var(--gt-row-group-border-top-width, 2px); }
 #speedup-summary .gt_row_group_first th { border-top-width: var(--gt-row-group-border-top-width, 2px); }
 #speedup-summary .gt_striped { color: var(--_gt-font-color-row-striping); background-color: var(--gt-row-striping-background-color, var(--_gt-stripe)); }
 #speedup-summary .gt_table_body { border-top-style: var(--gt-table-body-border-top-style, solid); border-top-width: var(--gt-table-body-border-top-width, 2px); border-top-color: var(--gt-table-body-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-table-body-border-bottom-style, solid); border-bottom-width: var(--gt-table-body-border-bottom-width, 2px); border-bottom-color: var(--gt-table-body-border-bottom-color, var(--_gt-border)); }
 #speedup-summary .gt_summary_row { color: var(--_gt-font-color-summary-row); background-color: var(--gt-summary-row-background-color, var(--_gt-background)); text-transform: var(--gt-summary-row-text-transform, inherit); padding-top: var(--gt-summary-row-padding, 8px); padding-bottom: var(--gt-summary-row-padding, 8px); padding-left: var(--gt-summary-row-padding-horizontal, 5px); padding-right: var(--gt-summary-row-padding-horizontal, 5px); }
 #speedup-summary .gt_first_summary_row { border-top-style: var(--gt-summary-row-border-style, solid); border-top-width: var(--gt-summary-row-border-width, 2px); border-top-color: var(--gt-summary-row-border-color, var(--_gt-border)); }
 #speedup-summary .gt_last_summary_row_top { border-bottom-style: var(--gt-summary-row-border-style, solid); border-bottom-width: var(--gt-summary-row-border-width, 2px); border-bottom-color: var(--gt-summary-row-border-color, var(--_gt-border)); }
 #speedup-summary .gt_grand_summary_row { color: var(--_gt-font-color-grand-summary-row); background-color: var(--gt-grand-summary-row-background-color, var(--_gt-background)); text-transform: var(--gt-grand-summary-row-text-transform, inherit); padding-top: var(--gt-grand-summary-row-padding, 8px); padding-bottom: var(--gt-grand-summary-row-padding, 8px); padding-left: var(--gt-grand-summary-row-padding-horizontal, 5px); padding-right: var(--gt-grand-summary-row-padding-horizontal, 5px); }
 #speedup-summary .gt_first_grand_summary_row_bottom { border-top-style: var(--gt-grand-summary-row-border-style, double); border-top-width: var(--gt-grand-summary-row-border-width, 6px); border-top-color: var(--gt-grand-summary-row-border-color, var(--_gt-border)); }
 #speedup-summary .gt_last_grand_summary_row_top { border-bottom-style: var(--gt-grand-summary-row-border-style, double); border-bottom-width: var(--gt-grand-summary-row-border-width, 6px); border-bottom-color: var(--gt-grand-summary-row-border-color, var(--_gt-border)); }
 #speedup-summary .gt_sourcenotes { color: var(--_gt-font-color-source-notes); background-color: var(--gt-source-notes-background-color, var(--_gt-background)); border-bottom-style: var(--gt-source-notes-border-bottom-style, none); border-bottom-width: var(--gt-source-notes-border-bottom-width, 2px); border-bottom-color: var(--gt-source-notes-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-source-notes-border-lr-style, none); border-left-width: var(--gt-source-notes-border-lr-width, 2px); border-left-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-source-notes-border-lr-style, none); border-right-width: var(--gt-source-notes-border-lr-width, 2px); border-right-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); }
 #speedup-summary .gt_sourcenote { font-size: var(--gt-source-notes-font-size, 90%); padding-top: var(--gt-source-notes-padding, 4px); padding-bottom: var(--gt-source-notes-padding, 4px); padding-left: var(--gt-source-notes-padding-horizontal, 5px); padding-right: var(--gt-source-notes-padding-horizontal, 5px); text-align: left; }
 #speedup-summary .gt_left { text-align: left; }
 #speedup-summary .gt_center { text-align: center; }
 #speedup-summary .gt_right { text-align: right; font-variant-numeric: tabular-nums; }
 #speedup-summary .gt_font_normal { font-weight: normal; }
 #speedup-summary .gt_font_bold { font-weight: bold; }
 #speedup-summary .gt_font_italic { font-style: italic; }
 #speedup-summary .gt_super { font-size: 65%; }
 #speedup-summary .gt_footnotes { color: var(--_gt-font-color-footnotes); background-color: var(--gt-footnotes-background-color, var(--_gt-background)); border-bottom-style: none; border-bottom-width: 2px; border-bottom-color: #D3D3D3; border-left-style: none; border-left-width: 2px; border-left-color: #D3D3D3; border-right-style: none; border-right-width: 2px; border-right-color: #D3D3D3; }
 #speedup-summary .gt_footnote { margin: 0px; font-size: 90%; padding-top: 4px; padding-bottom: 4px; padding-left: 5px; padding-right: 5px; }
 #speedup-summary .gt_sourcenotes { color: var(--_gt-font-color-source-notes); background-color: var(--gt-source-notes-background-color, var(--_gt-background)); border-bottom-style: var(--gt-source-notes-border-bottom-style, none); border-bottom-width: var(--gt-source-notes-border-bottom-width, 2px); border-bottom-color: var(--gt-source-notes-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-source-notes-border-lr-style, none); border-left-width: var(--gt-source-notes-border-lr-width, 2px); border-left-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-source-notes-border-lr-style, none); border-right-width: var(--gt-source-notes-border-lr-width, 2px); border-right-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); }
 #speedup-summary .gt_sourcenote { font-size: var(--gt-source-notes-font-size, 90%); padding-top: var(--gt-source-notes-padding, 4px); padding-bottom: var(--gt-source-notes-padding, 4px); padding-left: var(--gt-source-notes-padding-horizontal, 5px); padding-right: var(--gt-source-notes-padding-horizontal, 5px); text-align: left; }
 #speedup-summary .gt_footnote_marks { font-size: 75%; vertical-align: 0.4em; position: initial; }
 #speedup-summary .gt_asterisk { font-size: 100%; vertical-align: 0; }
 #speedup-summary .gt_table a { color: inherit; font-weight: inherit; text-decoration: underline; text-underline-position: under; text-underline-offset: auto; }
</style>
<table class="gt_table" aria-labelledby="speedup-summary-title" aria-describedby="speedup-summary-subtitle" data-quarto-disable-processing="false" data-quarto-bootstrap="false">
<thead>
  <tr class="gt_heading">
    <td colspan="7" class="gt_heading gt_title gt_font_normal" id="speedup-summary-title">Speedup vs scipy</td>
  </tr>
  <tr class="gt_heading">
    <td colspan="7" class="gt_heading gt_subtitle gt_font_normal gt_bottom_border" id="speedup-summary-subtitle">median and geometric mean over each row&#x27;s distributions and methods</td>
  </tr>
<tr class="gt_col_headings gt_spanner_row">
  <th class="gt_col_heading gt_columns_bottom_border gt_left" rowspan="2" colspan="1" scope="col" id="speedup-summary-methods">methods</th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="2" scope="colgroup" id="speedup-summary-10k-rows">
    <span class="gt_column_spanner">10k rows</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="2" scope="colgroup" id="speedup-summary-100k-rows">
    <span class="gt_column_spanner">100k rows</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="2" scope="colgroup" id="speedup-summary-1M-rows">
    <span class="gt_column_spanner">1M rows</span>
  </th>
</tr>
<tr class="gt_col_headings">
  <th class="gt_col_heading gt_columns_bottom_border gt_right" rowspan="1" colspan="1" scope="col" id="speedup-summary-median_10000">median</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_right" rowspan="1" colspan="1" scope="col" id="speedup-summary-geometric_mean_10000">geo‑mean</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_right" rowspan="1" colspan="1" scope="col" id="speedup-summary-median_100000">median</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_right" rowspan="1" colspan="1" scope="col" id="speedup-summary-geometric_mean_100000">geo‑mean</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_right" rowspan="1" colspan="1" scope="col" id="speedup-summary-median_1000000">median</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_right" rowspan="1" colspan="1" scope="col" id="speedup-summary-geometric_mean_1000000">geo‑mean</th>
</tr>
</thead>
<tbody class="gt_table_body">
  <tr class="gt_group_heading_row">
    <th class="gt_group_heading" colspan="7" scope="colgroup" id="speedup-summary-column" style="font-weight: bold;">column</th>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-1" class="gt_row gt_left gt_stub">pdf/pmf, log_pdf/log_pmf, cdf, log_cdf, sf, log_sf</th>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-summary-column speedup-summary-stub-1 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">1.4×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-summary-column speedup-summary-stub-1 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">1.8×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-summary-column speedup-summary-stub-1 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">4.9×</td>
    <td style="color: #000000; background-color: #aed2fe;" headers="speedup-summary-column speedup-summary-stub-1 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">5.9×</td>
    <td style="color: #000000; background-color: #9ecafd;" headers="speedup-summary-column speedup-summary-stub-1 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">8.1×</td>
    <td style="color: #000000; background-color: #9bc8fd;" headers="speedup-summary-column speedup-summary-stub-1 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">8.7×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-2" class="gt_row gt_left gt_stub">ppf, isf</th>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-summary-column speedup-summary-stub-2 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">2.2×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-summary-column speedup-summary-stub-2 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">3×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-summary-column speedup-summary-stub-2 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">5×</td>
    <td style="color: #000000; background-color: #a7cefe;" headers="speedup-summary-column speedup-summary-stub-2 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">6.8×</td>
    <td style="color: #000000; background-color: #a8cffe;" headers="speedup-summary-column speedup-summary-stub-2 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">6.7×</td>
    <td style="color: #000000; background-color: #94c5fd;" headers="speedup-summary-column speedup-summary-stub-2 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">9.8×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-3" class="gt_row gt_left gt_stub">sample, samples</th>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-summary-column speedup-summary-stub-3 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">2.2×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-summary-column speedup-summary-stub-3 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">2.4×</td>
    <td style="color: #000000; background-color: #aad0fe;" headers="speedup-summary-column speedup-summary-stub-3 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">6.5×</td>
    <td style="color: #000000; background-color: #a2ccfd;" headers="speedup-summary-column speedup-summary-stub-3 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">7.6×</td>
    <td style="color: #000000; background-color: #a6cefd;" headers="speedup-summary-column speedup-summary-stub-3 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">7×</td>
    <td style="color: #000000; background-color: #97c7fd;" headers="speedup-summary-column speedup-summary-stub-3 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">9.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-4" class="gt_row gt_left gt_stub">mean, variance, std, entropy</th>
    <td style="color: #000000; background-color: #fff6ec;" headers="speedup-summary-column speedup-summary-stub-4 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">0.73×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-summary-column speedup-summary-stub-4 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">1.5×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-summary-column speedup-summary-stub-4 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">4.2×</td>
    <td style="color: #000000; background-color: #9cc9fd;" headers="speedup-summary-column speedup-summary-stub-4 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">8.4×</td>
    <td style="color: #000000; background-color: #8cbafa;" headers="speedup-summary-column speedup-summary-stub-4 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">12×</td>
    <td style="color: #FFFFFF; background-color: #799ff2;" headers="speedup-summary-column speedup-summary-stub-4 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">20×</td>
  </tr>
  <tr class="gt_group_heading_row">
    <th class="gt_group_heading" colspan="7" scope="colgroup" id="speedup-summary-scalar" style="font-weight: bold;">scalar</th>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-5" class="gt_row gt_left gt_stub">pdf/pmf, log_pdf/log_pmf, cdf, log_cdf, sf, log_sf</th>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-summary-scalar speedup-summary-stub-5 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">1.5×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-summary-scalar speedup-summary-stub-5 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">1.8×</td>
    <td style="color: #000000; background-color: #b2d3fe;" headers="speedup-summary-scalar speedup-summary-stub-5 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">5.5×</td>
    <td style="color: #000000; background-color: #abd0fe;" headers="speedup-summary-scalar speedup-summary-stub-5 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">6.3×</td>
    <td style="color: #000000; background-color: #93c5fd;" headers="speedup-summary-scalar speedup-summary-stub-5 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">10×</td>
    <td style="color: #000000; background-color: #91c2fc;" headers="speedup-summary-scalar speedup-summary-stub-5 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">11×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-6" class="gt_row gt_left gt_stub">ppf, isf</th>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-summary-scalar speedup-summary-stub-6 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">1.6×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-summary-scalar speedup-summary-stub-6 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">2.3×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-summary-scalar speedup-summary-stub-6 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">4.4×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-summary-scalar speedup-summary-stub-6 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">5.8×</td>
    <td style="color: #000000; background-color: #aad0fe;" headers="speedup-summary-scalar speedup-summary-stub-6 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">6.5×</td>
    <td style="color: #000000; background-color: #9bc8fd;" headers="speedup-summary-scalar speedup-summary-stub-6 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">8.7×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-7" class="gt_row gt_left gt_stub">sample, samples</th>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-summary-scalar speedup-summary-stub-7 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">1.8×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-summary-scalar speedup-summary-stub-7 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">1.7×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-summary-scalar speedup-summary-stub-7 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">5.9×</td>
    <td style="color: #000000; background-color: #aed2fe;" headers="speedup-summary-scalar speedup-summary-stub-7 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">6×</td>
    <td style="color: #000000; background-color: #a4cdfd;" headers="speedup-summary-scalar speedup-summary-stub-7 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">7.2×</td>
    <td style="color: #000000; background-color: #9dcafd;" headers="speedup-summary-scalar speedup-summary-stub-7 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">8.3×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-8" class="gt_row gt_left gt_stub">mean, variance, std, entropy</th>
    <td style="color: #000000; background-color: #fcb872;" headers="speedup-summary-scalar speedup-summary-stub-8 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">0.097×</td>
    <td style="color: #000000; background-color: #febe7c;" headers="speedup-summary-scalar speedup-summary-stub-8 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">0.11×</td>
    <td style="color: #000000; background-color: #fdba75;" headers="speedup-summary-scalar speedup-summary-stub-8 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">0.1×</td>
    <td style="color: #000000; background-color: #febf7e;" headers="speedup-summary-scalar speedup-summary-stub-8 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">0.12×</td>
    <td style="color: #000000; background-color: #fdba74;" headers="speedup-summary-scalar speedup-summary-stub-8 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">0.1×</td>
    <td style="color: #000000; background-color: #febf7e;" headers="speedup-summary-scalar speedup-summary-stub-8 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">0.12×</td>
  </tr>
  <tr class="gt_group_heading_row">
    <th class="gt_group_heading" colspan="7" scope="colgroup" id="speedup-summary-broadcast" style="font-weight: bold;">broadcast</th>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-9" class="gt_row gt_left gt_stub">pdf/pmf, log_pdf/log_pmf, cdf, log_cdf, sf, log_sf</th>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-summary-broadcast speedup-summary-stub-9 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">1.4×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-summary-broadcast speedup-summary-stub-9 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">1.7×</td>
    <td style="color: #000000; background-color: #b2d4fe;" headers="speedup-summary-broadcast speedup-summary-stub-9 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">5.5×</td>
    <td style="color: #000000; background-color: #acd1fe;" headers="speedup-summary-broadcast speedup-summary-stub-9 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">6.2×</td>
    <td style="color: #000000; background-color: #94c5fd;" headers="speedup-summary-broadcast speedup-summary-stub-9 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">9.9×</td>
    <td style="color: #000000; background-color: #91c2fc;" headers="speedup-summary-broadcast speedup-summary-stub-9 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">11×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-10" class="gt_row gt_left gt_stub">ppf, isf</th>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-summary-broadcast speedup-summary-stub-10 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">1.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-summary-broadcast speedup-summary-stub-10 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">2.2×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-summary-broadcast speedup-summary-stub-10 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">4.4×</td>
    <td style="color: #000000; background-color: #b1d3fe;" headers="speedup-summary-broadcast speedup-summary-stub-10 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">5.6×</td>
    <td style="color: #000000; background-color: #aad0fe;" headers="speedup-summary-broadcast speedup-summary-stub-10 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">6.5×</td>
    <td style="color: #000000; background-color: #99c8fd;" headers="speedup-summary-broadcast speedup-summary-stub-10 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">9×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-11" class="gt_row gt_left gt_stub">sample, samples</th>
    <td style="color: #000000; background-color: #fff8f0;" headers="speedup-summary-broadcast speedup-summary-stub-11 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">0.79×</td>
    <td style="color: #000000; background-color: #fff9f2;" headers="speedup-summary-broadcast speedup-summary-stub-11 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">0.81×</td>
    <td style="color: #000000; background-color: #c1dcfe;" headers="speedup-summary-broadcast speedup-summary-stub-11 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">4×</td>
    <td style="color: #000000; background-color: #c3ddfe;" headers="speedup-summary-broadcast speedup-summary-stub-11 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">3.8×</td>
    <td style="color: #000000; background-color: #aed2fe;" headers="speedup-summary-broadcast speedup-summary-stub-11 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">6×</td>
    <td style="color: #000000; background-color: #aad0fe;" headers="speedup-summary-broadcast speedup-summary-stub-11 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">6.4×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-summary-stub-12" class="gt_row gt_left gt_stub">mean, variance, std, entropy</th>
    <td style="color: #000000; background-color: #fab36e;" headers="speedup-summary-broadcast speedup-summary-stub-12 speedup-summary-10k-rows speedup-summary-median_10000" class="gt_row gt_right">0.088×</td>
    <td style="color: #000000; background-color: #fdba74;" headers="speedup-summary-broadcast speedup-summary-stub-12 speedup-summary-10k-rows speedup-summary-geometric_mean_10000" class="gt_row gt_right">0.1×</td>
    <td style="color: #000000; background-color: #fab26d;" headers="speedup-summary-broadcast speedup-summary-stub-12 speedup-summary-100k-rows speedup-summary-median_100000" class="gt_row gt_right">0.086×</td>
    <td style="color: #000000; background-color: #fdb973;" headers="speedup-summary-broadcast speedup-summary-stub-12 speedup-summary-100k-rows speedup-summary-geometric_mean_100000" class="gt_row gt_right">0.099×</td>
    <td style="color: #000000; background-color: #fab36e;" headers="speedup-summary-broadcast speedup-summary-stub-12 speedup-summary-1M-rows speedup-summary-median_1000000" class="gt_row gt_right">0.087×</td>
    <td style="color: #000000; background-color: #fdbb75;" headers="speedup-summary-broadcast speedup-summary-stub-12 speedup-summary-1M-rows speedup-summary-geometric_mean_1000000" class="gt_row gt_right">0.1×</td>
  </tr>
</tbody>
</table>
</div>

Each cell is a speedup, the median time of `scipy` (scipy's frozen API on NumPy arrays already in memory) over that of
`polars_stats` on the same method and inputs: above 1x, polars-stats is faster. A summary cell is the median, then the
geometric mean, over every distribution and method in its row.

The bold row groups are the three ways to give a distribution its parameters. Each is a separate code path on both
sides, so compare within a group, never across:

* **column**: every parameter is a column, so each row has its own distribution (the per-row workload polars-stats is
    built for).
* **scalar**: every parameter is a Python number, which takes polars-stats' constant-parameter fast path.
* **broadcast**: every parameter is a length-1 expression such as `pl.lit(2.0)`, broadcast to every row.

In `scalar` and `broadcast` a moment is a single number, so its time is almost all the fixed cost of building and
collecting a query, which scipy does not pay.

`scipy` is scipy at its cheapest. Inside a Polars pipeline, and above all a `LazyFrame`, it also pays to move the data
out and the result back in (`to_numpy()` and a new column, or a `map_batches` call): a fixed cost per call plus one copy
of the data. The speedup a pipeline sees is therefore larger, most of all at small row counts ([measured
here](https://github.com/FBruzzesi/polars-stats/tree/main/tools/benchmarks#the-three-scipy-contenders-mostly-measure-the-same-thing)).

Cells whose outputs failed the correctness check, that ran while the machine's load rose by more than 1 or while another
process took CPU time from them, whose speedups disagreed between runs by more than 10% or that some runs did not
measure are left out. The numbers belong to this machine, so measure on yours before relying on them: clone the
repository, build it with `make install-release` and run:

```bash
uv run --group tools -m tools.benchmarks.run --rows 10_000 100_000 1_000_000 --challengers scipy
```

<details>
<summary>Every cell in the <strong>column</strong> regime</summary>

<div id="speedup-column" style="padding-left:0px;padding-right:0px;padding-top:10px;padding-bottom:10px;overflow-x:auto;overflow-y:auto;width:auto;height:auto;">
<style>
#speedup-column table {
          font-family: var(--gt-font-family, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Helvetica Neue', 'Fira Sans', 'Droid Sans', Arial, sans-serif);
          -webkit-font-smoothing: antialiased;
          -moz-osx-font-smoothing: grayscale;
        }
#speedup-column {
  --_gt-background: var(--gt-table-background-color, var(--gt-color-background, #FFFFFF));
  --_gt-border: var(--gt-color-border, #D3D3D3);
  --_gt-border-strong: var(--gt-color-border-strong, #A8A8A8);
  --_gt-stripe: var(--gt-color-stripe, #F4F4F4);
  --_gt-text-dark: var(--gt-table-font-color, var(--gt-color-foreground, #333333));
  --_gt-text-light: var(--gt-table-font-color-light, #FFFFFF);
  --_gt-font-color-table: var(--_gt-text-dark);
  --_gt-font-color-heading: var(--_gt-text-dark);
  --_gt-font-color-column-labels: var(--_gt-text-dark);
  --_gt-font-color-row-group: var(--_gt-text-dark);
  --_gt-font-color-stub: var(--_gt-text-dark);
  --_gt-font-color-stub-row-group: var(--_gt-text-dark);
  --_gt-font-color-summary-row: var(--_gt-text-dark);
  --_gt-font-color-grand-summary-row: var(--_gt-text-dark);
  --_gt-font-color-footnotes: var(--_gt-text-dark);
  --_gt-font-color-source-notes: var(--_gt-text-dark);
  --_gt-font-color-row-striping: var(--_gt-text-dark);
  --gt-table-font-size: 13px;
  --gt-heading-padding-horizontal: 2px;
  --gt-column-labels-padding-horizontal: 2px;
  --gt-row-group-padding-horizontal: 2px;
  --gt-data-row-padding: 2px;
  --gt-data-row-padding-horizontal: 2px;
  --gt-source-notes-padding-horizontal: 2px;
}
@supports (color: light-dark(#000, #fff)) {
  #speedup-column {
    --_gt-background: light-dark(var(--gt-table-background-color, var(--gt-color-background, #FFFFFF)), var(--gt-table-background-color, var(--gt-color-background, #1E1E1E)));
    --_gt-border: light-dark(var(--gt-color-border, #D3D3D3), var(--gt-color-border, #4A4A4A));
    --_gt-border-strong: light-dark(var(--gt-color-border-strong, #A8A8A8), var(--gt-color-border-strong, #6E6E6E));
    --_gt-stripe: light-dark(var(--gt-color-stripe, #F4F4F4), var(--gt-color-stripe, #2A2A2A));
    --_gt-text-dark: light-dark(var(--gt-table-font-color, var(--gt-color-foreground, #333333)), var(--gt-table-font-color, #333333));
    --_gt-text-light: light-dark(var(--gt-table-font-color-light, #FFFFFF), var(--gt-table-font-color-light, var(--gt-color-foreground, #E0E0E0)));
    --_gt-font-color-table: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-heading: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-column-labels: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-row-group: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-stub: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-stub-row-group: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-summary-row: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-grand-summary-row: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-footnotes: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-source-notes: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-row-striping: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
  }
}
@layer {
  body[data-jp-theme-light="false"] #speedup-column,
  body.vscode-dark #speedup-column,
  body.vscode-high-contrast:not(.vscode-high-contrast-light) #speedup-column,
  body.quarto-dark #speedup-column,
  [data-bs-theme="dark"] #speedup-column,
  body.dark-theme[data-theme="dark"] #speedup-column {
    color-scheme: dark;
  }
  body[data-jp-theme-light="true"] #speedup-column,
  body.vscode-light #speedup-column,
  body.vscode-high-contrast-light #speedup-column,
  body.quarto-light #speedup-column,
  [data-bs-theme="light"] #speedup-column,
  body.light-theme[data-theme="light"] #speedup-column {
    color-scheme: light;
  }
}
@scope (body[data-jp-theme-light="false"], body.vscode-dark, body.vscode-high-contrast:not(.vscode-high-contrast-light), body.quarto-dark, [data-bs-theme="dark"], body.dark-theme[data-theme="dark"]) {
  #speedup-column {
    color-scheme: dark;
  }
}
@scope (body[data-jp-theme-light="true"], body.vscode-light, body.vscode-high-contrast-light, body.quarto-light, [data-bs-theme="light"], body.light-theme[data-theme="light"]) {
  #speedup-column {
    color-scheme: light;
  }
}
#speedup-column thead, #speedup-column tbody, #speedup-column tfoot, #speedup-column tr, #speedup-column td, #speedup-column th { border-style: none; }
#speedup-column tr { background-color: transparent; }
#speedup-column p { margin: 0; padding: 0; }
 #speedup-column .gt_table { display: table; border-collapse: collapse; line-height: normal; margin-left: var(--gt-table-margin-left, auto); margin-right: var(--gt-table-margin-right, auto); color: var(--_gt-font-color-table); font-size: var(--gt-table-font-size, var(--gt-font-size, 16px)); font-weight: var(--gt-table-font-weight, normal); font-style: var(--gt-table-font-style, normal); background-color: var(--_gt-background); width: var(--gt-table-width, auto); border-top-style: var(--gt-table-border-top-style, solid); border-top-width: var(--gt-table-border-top-width, 2px); border-top-color: var(--gt-table-border-top-color, var(--_gt-border-strong)); border-right-style: var(--gt-table-border-right-style, none); border-right-width: var(--gt-table-border-right-width, 2px); border-right-color: var(--gt-table-border-right-color, var(--_gt-border)); border-bottom-style: var(--gt-table-border-bottom-style, solid); border-bottom-width: var(--gt-table-border-bottom-width, 2px); border-bottom-color: var(--gt-table-border-bottom-color, var(--_gt-border-strong)); border-left-style: var(--gt-table-border-left-style, none); border-left-width: var(--gt-table-border-left-width, 2px); border-left-color: var(--gt-table-border-left-color, var(--_gt-border)); }
 #speedup-column .gt_caption { padding-top: 4px; padding-bottom: 4px; }
 #speedup-column .gt_title { color: var(--_gt-font-color-heading); font-size: var(--gt-heading-title-font-size, 125%); font-weight: var(--gt-heading-title-font-weight, initial); padding-top: var(--gt-heading-padding, 4px); padding-bottom: var(--gt-heading-padding, 4px); padding-left: var(--gt-heading-padding-horizontal, 5px); padding-right: var(--gt-heading-padding-horizontal, 5px); border-bottom-color: var(--_gt-background); border-bottom-width: 0; }
 #speedup-column .gt_subtitle { color: var(--_gt-font-color-heading); font-size: var(--gt-heading-subtitle-font-size, 85%); font-weight: var(--gt-heading-subtitle-font-weight, initial); padding-top: calc(var(--gt-heading-padding, 4px) - 1px); padding-bottom: calc(var(--gt-heading-padding, 4px) + 1px); padding-left: var(--gt-heading-padding-horizontal, 5px); padding-right: var(--gt-heading-padding-horizontal, 5px); border-top-color: var(--_gt-background); border-top-width: 0; }
 #speedup-column .gt_heading { background-color: var(--gt-heading-background-color, var(--_gt-background)); text-align: var(--gt-heading-align, center); border-bottom-color: var(--_gt-background); border-left-style: var(--gt-heading-border-lr-style, none); border-left-width: var(--gt-heading-border-lr-width, 1px); border-left-color: var(--gt-heading-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-heading-border-lr-style, none); border-right-width: var(--gt-heading-border-lr-width, 1px); border-right-color: var(--gt-heading-border-lr-color, var(--_gt-border)); }
 #speedup-column .gt_bottom_border { border-bottom-style: var(--gt-heading-border-bottom-style, solid); border-bottom-width: var(--gt-heading-border-bottom-width, 2px); border-bottom-color: var(--gt-heading-border-bottom-color, var(--_gt-border)); }
 #speedup-column .gt_col_headings { border-top-style: var(--gt-column-labels-border-top-style, solid); border-top-width: var(--gt-column-labels-border-top-width, 2px); border-top-color: var(--gt-column-labels-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-column-labels-border-bottom-style, solid); border-bottom-width: var(--gt-column-labels-border-bottom-width, 2px); border-bottom-color: var(--gt-column-labels-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-column-labels-border-lr-style, none); border-left-width: var(--gt-column-labels-border-lr-width, 1px); border-left-color: var(--gt-column-labels-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-column-labels-border-lr-style, none); border-right-width: var(--gt-column-labels-border-lr-width, 1px); border-right-color: var(--gt-column-labels-border-lr-color, var(--_gt-border)); }
 #speedup-column .gt_col_heading { color: var(--_gt-font-color-column-labels); background-color: var(--gt-column-labels-background-color, var(--_gt-background)); font-size: var(--gt-column-labels-font-size, 100%); font-weight: var(--gt-column-labels-font-weight, normal); text-transform: var(--gt-column-labels-text-transform, inherit); border-left-style: var(--gt-column-labels-vlines-style, none); border-left-width: var(--gt-column-labels-vlines-width, 1px); border-left-color: var(--gt-column-labels-vlines-color, var(--_gt-border)); border-right-style: var(--gt-column-labels-vlines-style, none); border-right-width: var(--gt-column-labels-vlines-width, 1px); border-right-color: var(--gt-column-labels-vlines-color, var(--_gt-border)); vertical-align: bottom; padding-top: var(--gt-column-labels-padding, 5px); padding-bottom: calc(var(--gt-column-labels-padding, 5px) + 1px); padding-left: var(--gt-column-labels-padding-horizontal, 5px); padding-right: var(--gt-column-labels-padding-horizontal, 5px); overflow-x: hidden; }
 #speedup-column .gt_column_spanner_outer { color: var(--_gt-font-color-column-labels); background-color: var(--gt-column-labels-background-color, var(--_gt-background)); font-size: var(--gt-column-labels-font-size, 100%); font-weight: var(--gt-column-labels-font-weight, normal); text-transform: var(--gt-column-labels-text-transform, inherit); padding-top: 0; padding-bottom: 0; padding-left: 4px; padding-right: 4px; }
 #speedup-column .gt_column_spanner_outer:first-child { padding-left: 0; }
 #speedup-column .gt_column_spanner_outer:last-child { padding-right: 0; }
 #speedup-column .gt_column_spanner { border-bottom-style: var(--gt-column-labels-border-bottom-style, solid); border-bottom-width: var(--gt-column-labels-border-bottom-width, 2px); border-bottom-color: var(--gt-column-labels-border-bottom-color, var(--_gt-border)); vertical-align: bottom; padding-top: var(--gt-column-labels-padding, 5px); padding-bottom: var(--gt-column-labels-padding, 5px); overflow-x: hidden; display: inline-block; width: 100%; }
 #speedup-column .gt_spanner_row { border-bottom-style: hidden; }
 #speedup-column .gt_group_heading { padding-top: var(--gt-row-group-padding, 8px); padding-bottom: var(--gt-row-group-padding, 8px); padding-left: var(--gt-row-group-padding-horizontal, 5px); padding-right: var(--gt-row-group-padding-horizontal, 5px); color: var(--_gt-font-color-row-group); background-color: var(--gt-row-group-background-color, var(--_gt-background)); font-size: var(--gt-row-group-font-size, 100%); font-weight: var(--gt-row-group-font-weight, initial); text-transform: var(--gt-row-group-text-transform, inherit); border-top-style: var(--gt-row-group-border-top-style, solid); border-top-width: var(--gt-row-group-border-top-width, 2px); border-top-color: var(--gt-row-group-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-row-group-border-bottom-style, solid); border-bottom-width: var(--gt-row-group-border-bottom-width, 2px); border-bottom-color: var(--gt-row-group-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-row-group-border-left-style, none); border-left-width: var(--gt-row-group-border-left-width, 1px); border-left-color: var(--gt-row-group-border-left-color, var(--_gt-border)); border-right-style: var(--gt-row-group-border-right-style, none); border-right-width: var(--gt-row-group-border-right-width, 1px); border-right-color: var(--gt-row-group-border-right-color, var(--_gt-border)); vertical-align: middle; text-align: left; }
 #speedup-column .gt_empty_group_heading { padding: 0.5px; color: var(--_gt-font-color-row-group); background-color: var(--gt-row-group-background-color, var(--_gt-background)); font-size: var(--gt-row-group-font-size, 100%); font-weight: var(--gt-row-group-font-weight, initial); border-top-style: var(--gt-row-group-border-top-style, solid); border-top-width: var(--gt-row-group-border-top-width, 2px); border-top-color: var(--gt-row-group-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-row-group-border-bottom-style, solid); border-bottom-width: var(--gt-row-group-border-bottom-width, 2px); border-bottom-color: var(--gt-row-group-border-bottom-color, var(--_gt-border)); vertical-align: middle; }
 #speedup-column .gt_from_md> :first-child { margin-top: 0; }
 #speedup-column .gt_from_md> :last-child { margin-bottom: 0; }
 #speedup-column .gt_row { padding-top: var(--gt-data-row-padding, 8px); padding-bottom: var(--gt-data-row-padding, 8px); padding-left: var(--gt-data-row-padding-horizontal, 5px); padding-right: var(--gt-data-row-padding-horizontal, 5px); margin: 10px; border-top-style: var(--gt-table-body-hlines-style, solid); border-top-width: var(--gt-table-body-hlines-width, 1px); border-top-color: var(--gt-table-body-hlines-color, var(--_gt-border)); border-left-style: var(--gt-table-body-vlines-style, none); border-left-width: var(--gt-table-body-vlines-width, 1px); border-left-color: var(--gt-table-body-vlines-color, var(--_gt-border)); border-right-style: var(--gt-table-body-vlines-style, none); border-right-width: var(--gt-table-body-vlines-width, 1px); border-right-color: var(--gt-table-body-vlines-color, var(--_gt-border)); vertical-align: middle; overflow-x: hidden; }
 #speedup-column .gt_stub { color: var(--_gt-font-color-stub); background-color: var(--gt-stub-background-color, var(--_gt-background)); font-size: var(--gt-stub-font-size, 100%); font-weight: var(--gt-stub-font-weight, initial); text-transform: var(--gt-stub-text-transform, inherit); border-right-style: var(--gt-stub-border-style, solid); border-right-width: var(--gt-stub-border-width, 2px); border-right-color: var(--gt-stub-border-color, var(--_gt-border)); padding-left: var(--gt-data-row-padding-horizontal, 5px); padding-right: var(--gt-data-row-padding-horizontal, 5px); }
 #speedup-column .gt_indent_1 { text-indent: var(--gt-stub-indent-length, 5px); }
 #speedup-column .gt_indent_2 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 2); }
 #speedup-column .gt_indent_3 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 3); }
 #speedup-column .gt_indent_4 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 4); }
 #speedup-column .gt_indent_5 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 5); }
 #speedup-column .gt_stub_row_group { color: var(--_gt-font-color-stub-row-group); background-color: var(--gt-stub-row-group-background-color, var(--_gt-background)); font-size: var(--gt-stub-row-group-font-size, 100%); font-weight: var(--gt-stub-row-group-font-weight, initial); text-transform: var(--gt-stub-row-group-text-transform, inherit); border-right-style: var(--gt-stub-row-group-border-style, solid); border-right-width: var(--gt-stub-row-group-border-width, 2px); border-right-color: var(--gt-stub-row-group-border-color, var(--_gt-border)); padding-left: var(--gt-row-group-padding-horizontal, 5px); padding-right: var(--gt-row-group-padding-horizontal, 5px); vertical-align: top; }
 #speedup-column .gt_row_group_first td { border-top-width: var(--gt-row-group-border-top-width, 2px); }
 #speedup-column .gt_row_group_first th { border-top-width: var(--gt-row-group-border-top-width, 2px); }
 #speedup-column .gt_striped { color: var(--_gt-font-color-row-striping); background-color: var(--gt-row-striping-background-color, var(--_gt-stripe)); }
 #speedup-column .gt_table_body { border-top-style: var(--gt-table-body-border-top-style, solid); border-top-width: var(--gt-table-body-border-top-width, 2px); border-top-color: var(--gt-table-body-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-table-body-border-bottom-style, solid); border-bottom-width: var(--gt-table-body-border-bottom-width, 2px); border-bottom-color: var(--gt-table-body-border-bottom-color, var(--_gt-border)); }
 #speedup-column .gt_summary_row { color: var(--_gt-font-color-summary-row); background-color: var(--gt-summary-row-background-color, var(--_gt-background)); text-transform: var(--gt-summary-row-text-transform, inherit); padding-top: var(--gt-summary-row-padding, 8px); padding-bottom: var(--gt-summary-row-padding, 8px); padding-left: var(--gt-summary-row-padding-horizontal, 5px); padding-right: var(--gt-summary-row-padding-horizontal, 5px); }
 #speedup-column .gt_first_summary_row { border-top-style: var(--gt-summary-row-border-style, solid); border-top-width: var(--gt-summary-row-border-width, 2px); border-top-color: var(--gt-summary-row-border-color, var(--_gt-border)); }
 #speedup-column .gt_last_summary_row_top { border-bottom-style: var(--gt-summary-row-border-style, solid); border-bottom-width: var(--gt-summary-row-border-width, 2px); border-bottom-color: var(--gt-summary-row-border-color, var(--_gt-border)); }
 #speedup-column .gt_grand_summary_row { color: var(--_gt-font-color-grand-summary-row); background-color: var(--gt-grand-summary-row-background-color, var(--_gt-background)); text-transform: var(--gt-grand-summary-row-text-transform, inherit); padding-top: var(--gt-grand-summary-row-padding, 8px); padding-bottom: var(--gt-grand-summary-row-padding, 8px); padding-left: var(--gt-grand-summary-row-padding-horizontal, 5px); padding-right: var(--gt-grand-summary-row-padding-horizontal, 5px); }
 #speedup-column .gt_first_grand_summary_row_bottom { border-top-style: var(--gt-grand-summary-row-border-style, double); border-top-width: var(--gt-grand-summary-row-border-width, 6px); border-top-color: var(--gt-grand-summary-row-border-color, var(--_gt-border)); }
 #speedup-column .gt_last_grand_summary_row_top { border-bottom-style: var(--gt-grand-summary-row-border-style, double); border-bottom-width: var(--gt-grand-summary-row-border-width, 6px); border-bottom-color: var(--gt-grand-summary-row-border-color, var(--_gt-border)); }
 #speedup-column .gt_sourcenotes { color: var(--_gt-font-color-source-notes); background-color: var(--gt-source-notes-background-color, var(--_gt-background)); border-bottom-style: var(--gt-source-notes-border-bottom-style, none); border-bottom-width: var(--gt-source-notes-border-bottom-width, 2px); border-bottom-color: var(--gt-source-notes-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-source-notes-border-lr-style, none); border-left-width: var(--gt-source-notes-border-lr-width, 2px); border-left-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-source-notes-border-lr-style, none); border-right-width: var(--gt-source-notes-border-lr-width, 2px); border-right-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); }
 #speedup-column .gt_sourcenote { font-size: var(--gt-source-notes-font-size, 90%); padding-top: var(--gt-source-notes-padding, 4px); padding-bottom: var(--gt-source-notes-padding, 4px); padding-left: var(--gt-source-notes-padding-horizontal, 5px); padding-right: var(--gt-source-notes-padding-horizontal, 5px); text-align: left; }
 #speedup-column .gt_left { text-align: left; }
 #speedup-column .gt_center { text-align: center; }
 #speedup-column .gt_right { text-align: right; font-variant-numeric: tabular-nums; }
 #speedup-column .gt_font_normal { font-weight: normal; }
 #speedup-column .gt_font_bold { font-weight: bold; }
 #speedup-column .gt_font_italic { font-style: italic; }
 #speedup-column .gt_super { font-size: 65%; }
 #speedup-column .gt_footnotes { color: var(--_gt-font-color-footnotes); background-color: var(--gt-footnotes-background-color, var(--_gt-background)); border-bottom-style: none; border-bottom-width: 2px; border-bottom-color: #D3D3D3; border-left-style: none; border-left-width: 2px; border-left-color: #D3D3D3; border-right-style: none; border-right-width: 2px; border-right-color: #D3D3D3; }
 #speedup-column .gt_footnote { margin: 0px; font-size: 90%; padding-top: 4px; padding-bottom: 4px; padding-left: 5px; padding-right: 5px; }
 #speedup-column .gt_sourcenotes { color: var(--_gt-font-color-source-notes); background-color: var(--gt-source-notes-background-color, var(--_gt-background)); border-bottom-style: var(--gt-source-notes-border-bottom-style, none); border-bottom-width: var(--gt-source-notes-border-bottom-width, 2px); border-bottom-color: var(--gt-source-notes-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-source-notes-border-lr-style, none); border-left-width: var(--gt-source-notes-border-lr-width, 2px); border-left-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-source-notes-border-lr-style, none); border-right-width: var(--gt-source-notes-border-lr-width, 2px); border-right-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); }
 #speedup-column .gt_sourcenote { font-size: var(--gt-source-notes-font-size, 90%); padding-top: var(--gt-source-notes-padding, 4px); padding-bottom: var(--gt-source-notes-padding, 4px); padding-left: var(--gt-source-notes-padding-horizontal, 5px); padding-right: var(--gt-source-notes-padding-horizontal, 5px); text-align: left; }
 #speedup-column .gt_footnote_marks { font-size: 75%; vertical-align: 0.4em; position: initial; }
 #speedup-column .gt_asterisk { font-size: 100%; vertical-align: 0; }
 #speedup-column .gt_table a { color: inherit; font-weight: inherit; text-decoration: underline; text-underline-position: under; text-underline-offset: auto; }
</style>
<table class="gt_table" aria-labelledby="speedup-column-title" aria-describedby="speedup-column-subtitle" data-quarto-disable-processing="false" data-quarto-bootstrap="false">
<thead>
  <tr class="gt_heading">
    <td colspan="18" class="gt_heading gt_title gt_font_normal" id="speedup-column-title"><strong>column</strong> regime</td>
  </tr>
  <tr class="gt_heading">
    <td colspan="18" class="gt_heading gt_subtitle gt_font_normal gt_bottom_border" id="speedup-column-subtitle">speedup vs scipy at each row count</td>
  </tr>
<tr class="gt_col_headings gt_spanner_row">
  <th class="gt_col_heading gt_columns_bottom_border gt_left" rowspan="2" colspan="2" scope="colgroup"></th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="6" scope="colgroup" id="speedup-column-density-and-probabilities">
    <span class="gt_column_spanner">density and probabilities</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="2" scope="colgroup" id="speedup-column-quantiles">
    <span class="gt_column_spanner">quantiles</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="4" scope="colgroup" id="speedup-column-sampling">
    <span class="gt_column_spanner">sampling</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="4" scope="colgroup" id="speedup-column-moments">
    <span class="gt_column_spanner">moments</span>
  </th>
</tr>
<tr class="gt_col_headings">
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-pdf-pmf">pdf/pmf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-log_pdf-log_pmf">log_pdf/log_pmf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-cdf">cdf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-log_cdf">log_cdf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-sf">sf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-log_sf">log_sf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-ppf">ppf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-isf">isf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-sample">sample</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-samples-5">samples ×5</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-samples-10">samples ×10</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-samples-20">samples ×20</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-mean">mean</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-variance">variance</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-std">std</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-column-entropy">entropy</th>
</tr>
</thead>
<tbody class="gt_table_body">
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-bernoulli">bernoulli</th>
    <th scope="row" id="speedup-column-stub-1" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fdfdff;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #fffefe;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.97×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #fff6ec;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.56×</td>
    <td style="color: #000000; background-color: #fff3e7;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.49×</td>
    <td style="color: #000000; background-color: #fff4ea;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.52×</td>
    <td style="color: #000000; background-color: #a8cffe;" headers="speedup-column-bernoulli speedup-column-stub-1 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">36×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-2" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">8.9×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #a0cbfd;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">48×</td>
    <td style="color: #000000; background-color: #a0cbfd;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">49×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">8.9×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #aad0fe;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">33×</td>
    <td style="color: #000000; background-color: #9ecafd;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">53×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-moments speedup-column-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-moments speedup-column-variance" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-moments speedup-column-std" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #82abf5;" headers="speedup-column-bernoulli speedup-column-stub-2 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">192×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-3" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #90c0fc;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">91×</td>
    <td style="color: #000000; background-color: #b1d3fe;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">26×</td>
    <td style="color: #000000; background-color: #a3ccfd;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">44×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #a6cefd;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">39×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #84aef6;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">171×</td>
    <td style="color: #000000; background-color: #83acf6;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">186×</td>
    <td style="color: #000000; background-color: #b3d4fe;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">24×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-moments speedup-column-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-moments speedup-column-std" class="gt_row gt_center">12×</td>
    <td style="color: #FFFFFF; background-color: #779cf1;" headers="speedup-column-bernoulli speedup-column-stub-3 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">328×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-beta">beta</th>
    <th scope="row" id="speedup-column-stub-4" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #a9cffe;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">34×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #a9cffe;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">34×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f7ff;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-moments speedup-column-mean" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fffdfa;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.87×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.78×</td>
    <td style="color: #FFFFFF; background-color: #4162df;" headers="speedup-column-beta speedup-column-stub-4 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">2709×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-5" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #9ecafd;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">52×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #9ecafd;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">52×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">7.3×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-moments speedup-column-mean" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-moments speedup-column-variance" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-moments speedup-column-std" class="gt_row gt_center">4.2×</td>
    <td style="color: #FFFFFF; background-color: #2350d9;" headers="speedup-column-beta speedup-column-stub-5 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">5355×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-6" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">8.1×</td>
    <td style="color: #000000; background-color: #9dcafd;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">53×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">8.1×</td>
    <td style="color: #000000; background-color: #9dcafd;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">53×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c5ddfe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">7.3×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-moments speedup-column-mean" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-moments speedup-column-variance" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-moments speedup-column-std" class="gt_row gt_center">6.7×</td>
    <td style="color: #FFFFFF; background-color: #1d4ed8;" headers="speedup-column-beta speedup-column-stub-6 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">5829×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-binomial">binomial</th>
    <th scope="row" id="speedup-column-stub-7" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">8.1×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #fff6ec;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.56×</td>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.5×</td>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.52×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-binomial speedup-column-stub-7 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-8" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #ecf3ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #b9d8fe;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-moments speedup-column-mean" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-moments speedup-column-variance" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #94c5fd;" headers="speedup-column-binomial speedup-column-stub-8 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">73×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-9" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #c3dcfe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #d9e8ff;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #bbd9fe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-moments speedup-column-mean" class="gt_row gt_center">9.2×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-moments speedup-column-variance" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-moments speedup-column-std" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #93c4fd;" headers="speedup-column-binomial speedup-column-stub-9 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">78×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-cauchy">cauchy</th>
    <th scope="row" id="speedup-column-stub-10" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff5eb;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">0.54×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #fff7ee;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.6×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #ecf3ff;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-moments speedup-column-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-moments speedup-column-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fff4e8;" headers="speedup-column-cauchy speedup-column-stub-10 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">0.49×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-11" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">9.8×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">9×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">9.2×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">7.4×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">7.4×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-moments speedup-column-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-moments speedup-column-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-column-cauchy speedup-column-stub-11 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">3.1×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-12" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #bfdbfe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">7.4×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-moments speedup-column-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-moments speedup-column-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-column-cauchy speedup-column-stub-12 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">7.6×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-chi">chi</th>
    <th scope="row" id="speedup-column-stub-13" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-moments speedup-column-mean" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-moments speedup-column-variance" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.8×</td>
    <td style="color: #FFFFFF; background-color: #5c7be7;" headers="speedup-column-chi speedup-column-stub-13 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">1072×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-14" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #bbd8fe;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #bbd8fe;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-moments speedup-column-mean" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-moments speedup-column-variance" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-moments speedup-column-std" class="gt_row gt_center">6.5×</td>
    <td style="color: #FFFFFF; background-color: #4162df;" headers="speedup-column-chi speedup-column-stub-14 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">2705×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-15" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-moments speedup-column-mean" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-moments speedup-column-variance" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-moments speedup-column-std" class="gt_row gt_center">7.7×</td>
    <td style="color: #FFFFFF; background-color: #385cdd;" headers="speedup-column-chi speedup-column-stub-15 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">3452×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-chisquared">chisquared</th>
    <th scope="row" id="speedup-column-stub-16" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #fff9f4;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.71×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #fff6ee;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.59×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.58×</td>
    <td style="color: #000000; background-color: #fff5ec;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.56×</td>
    <td style="color: #FFFFFF; background-color: #6180e9;" headers="speedup-column-chisquared speedup-column-stub-16 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">881×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-17" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #bbd8fe;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #bbd8fe;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-moments speedup-column-mean" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-moments speedup-column-variance" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-moments speedup-column-std" class="gt_row gt_center">3.4×</td>
    <td style="color: #FFFFFF; background-color: #4464e0;" headers="speedup-column-chisquared speedup-column-stub-17 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">2508×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-18" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #d9e8ff;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #b0d3fe;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-moments speedup-column-mean" class="gt_row gt_center">26×</td>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-moments speedup-column-variance" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-moments speedup-column-std" class="gt_row gt_center">12×</td>
    <td style="color: #FFFFFF; background-color: #3b5edd;" headers="speedup-column-chisquared speedup-column-stub-18 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">3196×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-discrete_uniform">discrete_uniform</th>
    <th scope="row" id="speedup-column-stub-19" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #aed2fe;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #9ac8fd;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">60×</td>
    <td style="color: #000000; background-color: #8bb8f9;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">119×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fff6ec;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.57×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.73×</td>
    <td style="color: #000000; background-color: #fffaf4;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.72×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-column-discrete_uniform speedup-column-stub-19 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">28×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-20" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #FFFFFF; background-color: #779bf1;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">333×</td>
    <td style="color: #FFFFFF; background-color: #6d8eed;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">535×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-moments speedup-column-mean" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-moments speedup-column-variance" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-moments speedup-column-std" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-20 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-21" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">8.1×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #FFFFFF; background-color: #6a8aec;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">614×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-moments speedup-column-mean" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-moments speedup-column-variance" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-moments speedup-column-std" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-discrete_uniform speedup-column-stub-21 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-exponential">exponential</th>
    <th scope="row" id="speedup-column-stub-22" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff8f2;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">0.67×</td>
    <td style="color: #000000; background-color: #fffaf6;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">0.76×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">0.74×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">0.58×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffecd9;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.31×</td>
    <td style="color: #000000; background-color: #fff3e7;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">0.48×</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">0.91×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #ffefe0;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.38×</td>
    <td style="color: #000000; background-color: #ffedda;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.32×</td>
    <td style="color: #000000; background-color: #ffefdf;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.38×</td>
    <td style="color: #000000; background-color: #fff4e8;" headers="speedup-column-exponential speedup-column-stub-22 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">0.5×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-23" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #f4f9ff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">7.3×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-moments speedup-column-mean" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-moments speedup-column-variance" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-exponential speedup-column-stub-23 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">3.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-24" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">9.7×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #c1dcfe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #c3dcfe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-moments speedup-column-mean" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-moments speedup-column-variance" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #c3ddfe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-moments speedup-column-std" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-exponential speedup-column-stub-24 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">7.7×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-gamma">gamma</th>
    <th scope="row" id="speedup-column-stub-25" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #fff7ee;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.59×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #fff3e6;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.47×</td>
    <td style="color: #000000; background-color: #fff2e4;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.44×</td>
    <td style="color: #000000; background-color: #fff2e5;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.46×</td>
    <td style="color: #FFFFFF; background-color: #6382e9;" headers="speedup-column-gamma speedup-column-stub-25 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">821×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-26" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-moments speedup-column-mean" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-moments speedup-column-variance" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.5×</td>
    <td style="color: #FFFFFF; background-color: #4767e1;" headers="speedup-column-gamma speedup-column-stub-26 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">2246×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-27" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #bbd9fe;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-moments speedup-column-mean" class="gt_row gt_center">9×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-moments speedup-column-variance" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-moments speedup-column-std" class="gt_row gt_center">8.4×</td>
    <td style="color: #FFFFFF; background-color: #4162df;" headers="speedup-column-gamma speedup-column-stub-27 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">2744×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-geometric">geometric</th>
    <th scope="row" id="speedup-column-stub-28" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">0.82×</td>
    <td style="color: #000000; background-color: #fffefe;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">0.96×</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">0.89×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">0.74×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #fff3e6;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.47×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #fffbf8;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.8×</td>
    <td style="color: #000000; background-color: #fff9f3;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.7×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.74×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-column-geometric speedup-column-stub-28 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">13×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-29" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #d2e4fe;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-moments speedup-column-mean" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-moments speedup-column-variance" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-moments speedup-column-std" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #97c7fd;" headers="speedup-column-geometric speedup-column-stub-29 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">67×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-30" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">8.9×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-moments speedup-column-mean" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-moments speedup-column-variance" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-moments speedup-column-std" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #8dbbfa;" headers="speedup-column-geometric speedup-column-stub-30 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">107×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-gumbel">gumbel</th>
    <th scope="row" id="speedup-column-stub-31" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fffdfa;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">0.86×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">0.93×</td>
    <td style="color: #000000; background-color: #fffcfa;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fff3e6;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.47×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">0.99×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #ffecd9;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.31×</td>
    <td style="color: #000000; background-color: #ffecd9;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.31×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-moments speedup-column-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fff3e6;" headers="speedup-column-gumbel speedup-column-stub-31 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">0.47×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-32" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d9e8ff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-moments speedup-column-mean" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-moments speedup-column-variance" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-column-gumbel speedup-column-stub-32 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">3.1×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-33" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">8.5×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">9.8×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-moments speedup-column-mean" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-moments speedup-column-variance" class="gt_row gt_center">7.4×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-moments speedup-column-std" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-gumbel speedup-column-stub-33 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">7.7×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-inversegamma">inversegamma</th>
    <th scope="row" id="speedup-column-stub-34" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #cae1fe;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">9.4×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #b2d4fe;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">25×</td>
    <td style="color: #000000; background-color: #a0cbfd;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">48×</td>
    <td style="color: #000000; background-color: #91c1fc;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">86×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.91×</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.9×</td>
    <td style="color: #FFFFFF; background-color: #6181e9;" headers="speedup-column-inversegamma speedup-column-stub-34 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">871×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-35" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #9cc9fd;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">57×</td>
    <td style="color: #000000; background-color: #8ab7f9;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">123×</td>
    <td style="color: #000000; background-color: #83acf6;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">185×</td>
    <td style="color: #000000; background-color: #7da3f3;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">252×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-moments speedup-column-mean" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-moments speedup-column-variance" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-moments speedup-column-std" class="gt_row gt_center">4.7×</td>
    <td style="color: #FFFFFF; background-color: #4565e0;" headers="speedup-column-inversegamma speedup-column-stub-35 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">2425×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-36" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #8dbcfa;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">105×</td>
    <td style="color: #000000; background-color: #83acf6;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">183×</td>
    <td style="color: #000000; background-color: #7fa7f4;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">221×</td>
    <td style="color: #000000; background-color: #7ca2f3;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">258×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-moments speedup-column-mean" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-moments speedup-column-variance" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #bfdbfe;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-moments speedup-column-std" class="gt_row gt_center">15×</td>
    <td style="color: #FFFFFF; background-color: #3e60de;" headers="speedup-column-inversegamma speedup-column-stub-36 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">2977×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-laplace">laplace</th>
    <th scope="row" id="speedup-column-stub-37" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff9f2;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">0.68×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #f9fcff;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #ffedda;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.32×</td>
    <td style="color: #000000; background-color: #ffebd7;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.3×</td>
    <td style="color: #000000; background-color: #ffeedc;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.35×</td>
    <td style="color: #000000; background-color: #fff2e5;" headers="speedup-column-laplace speedup-column-stub-37 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">0.45×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-38" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">8.9×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">7.4×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-moments speedup-column-mean" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-moments speedup-column-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-laplace speedup-column-stub-38 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">3.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-39" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">9.3×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-moments speedup-column-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-moments speedup-column-std" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-laplace speedup-column-stub-39 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">7.5×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-lognormal">lognormal</th>
    <th scope="row" id="speedup-column-stub-40" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #fff1e2;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.42×</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">0.92×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.74×</td>
    <td style="color: #000000; background-color: #fff0e0;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.39×</td>
    <td style="color: #000000; background-color: #fff1e3;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.43×</td>
    <td style="color: #000000; background-color: #b9d7fe;" headers="speedup-column-lognormal speedup-column-stub-40 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">19×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-41" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-moments speedup-column-mean" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-moments speedup-column-variance" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #8dbbfa;" headers="speedup-column-lognormal speedup-column-stub-41 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">108×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-42" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c5ddfe;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-moments speedup-column-mean" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-moments speedup-column-variance" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-moments speedup-column-std" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #7ea6f4;" headers="speedup-column-lognormal speedup-column-stub-42 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">229×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-negativebinomial">negativebinomial</th>
    <th scope="row" id="speedup-column-stub-43" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #b3d4fe;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #b3d4fe;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">24×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d2e4fe;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.81×</td>
    <td style="color: #000000; background-color: #fffcf9;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.83×</td>
    <td style="color: #000000; background-color: #fffcfa;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-negativebinomial speedup-column-stub-43 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-44" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">8.5×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #aed2fe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">9.9×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-moments speedup-column-mean" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-moments speedup-column-variance" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-moments speedup-column-std" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-negativebinomial speedup-column-stub-44 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-45" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">8.5×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #add1fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">30×</td>
    <td style="color: #000000; background-color: #add1fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">30×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">9.6×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">9.9×</td>
    <td style="color: #000000; background-color: #bddafe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-moments speedup-column-mean" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-moments speedup-column-variance" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-moments speedup-column-std" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-negativebinomial speedup-column-stub-45 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-normal">normal</th>
    <th scope="row" id="speedup-column-stub-46" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff9f2;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">0.68×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">0.92×</td>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #ffebd7;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.29×</td>
    <td style="color: #000000; background-color: #fff2e5;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">0.46×</td>
    <td style="color: #000000; background-color: #fffdfa;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">0.86×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #ffeedc;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.35×</td>
    <td style="color: #000000; background-color: #ffecd9;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.32×</td>
    <td style="color: #000000; background-color: #ffefdf;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.38×</td>
    <td style="color: #000000; background-color: #fff2e5;" headers="speedup-column-normal speedup-column-stub-46 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">0.45×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-47" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-moments speedup-column-mean" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-moments speedup-column-variance" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-normal speedup-column-stub-47 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">3.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-48" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #d9e8ff;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-moments speedup-column-mean" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-moments speedup-column-variance" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-moments speedup-column-std" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-normal speedup-column-stub-48 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">7.4×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-pareto">pareto</th>
    <th scope="row" id="speedup-column-stub-49" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffcfa;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #fffcf9;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">0.94×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.79×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.78×</td>
    <td style="color: #000000; background-color: #fffcf9;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.82×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-pareto speedup-column-stub-49 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">8.6×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-50" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">8.1×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-moments speedup-column-mean" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-moments speedup-column-std" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #a1cbfd;" headers="speedup-column-pareto speedup-column-stub-50 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">47×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-51" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #abd0fe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">32×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-moments speedup-column-mean" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-moments speedup-column-variance" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-moments speedup-column-std" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #90c1fc;" headers="speedup-column-pareto speedup-column-stub-51 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">88×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-poisson">poisson</th>
    <th scope="row" id="speedup-column-stub-52" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.93×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.94×</td>
    <td style="color: #000000; background-color: #88b3f8;" headers="speedup-column-poisson speedup-column-stub-52 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">142×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-53" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #acd1fe;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">31×</td>
    <td style="color: #000000; background-color: #acd1fe;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">31×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-moments speedup-column-mean" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-moments speedup-column-variance" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-moments speedup-column-std" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #86b0f7;" headers="speedup-column-poisson speedup-column-stub-53 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">158×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-54" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #aad0fe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">33×</td>
    <td style="color: #000000; background-color: #aad0fe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">33×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #a8cffe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-moments speedup-column-mean" class="gt_row gt_center">36×</td>
    <td style="color: #000000; background-color: #a8cffe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-moments speedup-column-variance" class="gt_row gt_center">36×</td>
    <td style="color: #000000; background-color: #b0d3fe;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-moments speedup-column-std" class="gt_row gt_center">26×</td>
    <td style="color: #000000; background-color: #84aef7;" headers="speedup-column-poisson speedup-column-stub-54 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">168×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-studentst">studentst</th>
    <th scope="row" id="speedup-column-stub-55" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.64×</td>
    <td style="color: #000000; background-color: #f9fcff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-moments speedup-column-mean" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-moments speedup-column-variance" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-moments speedup-column-std" class="gt_row gt_center">1.5×</td>
    <td style="color: #FFFFFF; background-color: #6989eb;" headers="speedup-column-studentst speedup-column-stub-55 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">635×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-56" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #ecf3ff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-moments speedup-column-mean" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-moments speedup-column-variance" class="gt_row gt_center">9.3×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-moments speedup-column-std" class="gt_row gt_center">9.5×</td>
    <td style="color: #FFFFFF; background-color: #5271e4;" headers="speedup-column-studentst speedup-column-stub-56 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">1549×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-57" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #9cc9fd;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-moments speedup-column-mean" class="gt_row gt_center">57×</td>
    <td style="color: #000000; background-color: #b9d7fe;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-moments speedup-column-variance" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-moments speedup-column-std" class="gt_row gt_center">22×</td>
    <td style="color: #FFFFFF; background-color: #506ee3;" headers="speedup-column-studentst speedup-column-stub-57 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">1710×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-triangular">triangular</th>
    <th scope="row" id="speedup-column-stub-58" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #fffcfa;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #fff9f2;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.67×</td>
    <td style="color: #000000; background-color: #fff8f0;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.63×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-column-triangular speedup-column-stub-58 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">28×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-59" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">9.3×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #e7f0ff;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #bbd8fe;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-moments speedup-column-mean" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-moments speedup-column-std" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #86b1f7;" headers="speedup-column-triangular speedup-column-stub-59 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">154×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-60" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #b1d3fe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">25×</td>
    <td style="color: #000000; background-color: #c3ddfe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">9.8×</td>
    <td style="color: #000000; background-color: #c3ddfe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #c7defe;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-moments speedup-column-mean" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-moments speedup-column-variance" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-moments speedup-column-std" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #7ea5f4;" headers="speedup-column-triangular speedup-column-stub-60 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">234×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-uniform">uniform</th>
    <th scope="row" id="speedup-column-stub-61" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">0.58×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #fff6ec;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">0.57×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">0.58×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">0.94×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffe9d2;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">0.25×</td>
    <td style="color: #000000; background-color: #fff2e4;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">0.44×</td>
    <td style="color: #000000; background-color: #fffcf9;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">0.83×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #ffecd8;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.31×</td>
    <td style="color: #000000; background-color: #ffebd7;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.3×</td>
    <td style="color: #000000; background-color: #ffefde;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-moments speedup-column-std" class="gt_row gt_center">0.36×</td>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-column-uniform speedup-column-stub-61 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">0.51×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-62" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f6f9ff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-moments speedup-column-mean" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-moments speedup-column-variance" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-column-uniform speedup-column-stub-62 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">3.1×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-63" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cae1fe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">9.4×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c1dcfe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-moments speedup-column-mean" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-moments speedup-column-variance" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-moments speedup-column-std" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-column-uniform speedup-column-stub-63 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">5.9×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-column-weibull">weibull</th>
    <th scope="row" id="speedup-column-stub-64" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">0.89×</td>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">0.82×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #fff9f2;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-moments speedup-column-mean" class="gt_row gt_center">0.68×</td>
    <td style="color: #000000; background-color: #fffefe;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-moments speedup-column-variance" class="gt_row gt_center">0.97×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-moments speedup-column-std" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-column-weibull speedup-column-stub-64 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">10×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-65" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-moments speedup-column-mean" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-moments speedup-column-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #9cc9fd;" headers="speedup-column-weibull speedup-column-stub-65 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">55×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-column-stub-66" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-density-and-probabilities speedup-column-pdf-pmf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-density-and-probabilities speedup-column-log_pdf-log_pmf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-density-and-probabilities speedup-column-cdf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-density-and-probabilities speedup-column-log_cdf" class="gt_row gt_center">8.5×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-density-and-probabilities speedup-column-sf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-density-and-probabilities speedup-column-log_sf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-quantiles speedup-column-ppf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-quantiles speedup-column-isf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-sampling speedup-column-sample" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-sampling speedup-column-samples-5" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-sampling speedup-column-samples-10" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-sampling speedup-column-samples-20" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-moments speedup-column-mean" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-moments speedup-column-variance" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-moments speedup-column-std" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #91c2fc;" headers="speedup-column-weibull speedup-column-stub-66 speedup-column-moments speedup-column-entropy" class="gt_row gt_center">85×</td>
  </tr>
</tbody>
<tfoot><tr class="gt_sourcenotes"><td class="gt_sourcenote" colspan="18"><span class="gt_from_md">– marks a cell that was not measured (a moment the distribution does not define) or that was left out after a failed check.</span></td></tr></tfoot>
</table>
</div>

</details>

<details>
<summary>Every cell in the <strong>scalar</strong> regime</summary>

<div id="speedup-scalar" style="padding-left:0px;padding-right:0px;padding-top:10px;padding-bottom:10px;overflow-x:auto;overflow-y:auto;width:auto;height:auto;">
<style>
#speedup-scalar table {
          font-family: var(--gt-font-family, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Helvetica Neue', 'Fira Sans', 'Droid Sans', Arial, sans-serif);
          -webkit-font-smoothing: antialiased;
          -moz-osx-font-smoothing: grayscale;
        }
#speedup-scalar {
  --_gt-background: var(--gt-table-background-color, var(--gt-color-background, #FFFFFF));
  --_gt-border: var(--gt-color-border, #D3D3D3);
  --_gt-border-strong: var(--gt-color-border-strong, #A8A8A8);
  --_gt-stripe: var(--gt-color-stripe, #F4F4F4);
  --_gt-text-dark: var(--gt-table-font-color, var(--gt-color-foreground, #333333));
  --_gt-text-light: var(--gt-table-font-color-light, #FFFFFF);
  --_gt-font-color-table: var(--_gt-text-dark);
  --_gt-font-color-heading: var(--_gt-text-dark);
  --_gt-font-color-column-labels: var(--_gt-text-dark);
  --_gt-font-color-row-group: var(--_gt-text-dark);
  --_gt-font-color-stub: var(--_gt-text-dark);
  --_gt-font-color-stub-row-group: var(--_gt-text-dark);
  --_gt-font-color-summary-row: var(--_gt-text-dark);
  --_gt-font-color-grand-summary-row: var(--_gt-text-dark);
  --_gt-font-color-footnotes: var(--_gt-text-dark);
  --_gt-font-color-source-notes: var(--_gt-text-dark);
  --_gt-font-color-row-striping: var(--_gt-text-dark);
  --gt-table-font-size: 13px;
  --gt-heading-padding-horizontal: 2px;
  --gt-column-labels-padding-horizontal: 2px;
  --gt-row-group-padding-horizontal: 2px;
  --gt-data-row-padding: 2px;
  --gt-data-row-padding-horizontal: 2px;
  --gt-source-notes-padding-horizontal: 2px;
}
@supports (color: light-dark(#000, #fff)) {
  #speedup-scalar {
    --_gt-background: light-dark(var(--gt-table-background-color, var(--gt-color-background, #FFFFFF)), var(--gt-table-background-color, var(--gt-color-background, #1E1E1E)));
    --_gt-border: light-dark(var(--gt-color-border, #D3D3D3), var(--gt-color-border, #4A4A4A));
    --_gt-border-strong: light-dark(var(--gt-color-border-strong, #A8A8A8), var(--gt-color-border-strong, #6E6E6E));
    --_gt-stripe: light-dark(var(--gt-color-stripe, #F4F4F4), var(--gt-color-stripe, #2A2A2A));
    --_gt-text-dark: light-dark(var(--gt-table-font-color, var(--gt-color-foreground, #333333)), var(--gt-table-font-color, #333333));
    --_gt-text-light: light-dark(var(--gt-table-font-color-light, #FFFFFF), var(--gt-table-font-color-light, var(--gt-color-foreground, #E0E0E0)));
    --_gt-font-color-table: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-heading: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-column-labels: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-row-group: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-stub: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-stub-row-group: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-summary-row: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-grand-summary-row: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-footnotes: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-source-notes: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-row-striping: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
  }
}
@layer {
  body[data-jp-theme-light="false"] #speedup-scalar,
  body.vscode-dark #speedup-scalar,
  body.vscode-high-contrast:not(.vscode-high-contrast-light) #speedup-scalar,
  body.quarto-dark #speedup-scalar,
  [data-bs-theme="dark"] #speedup-scalar,
  body.dark-theme[data-theme="dark"] #speedup-scalar {
    color-scheme: dark;
  }
  body[data-jp-theme-light="true"] #speedup-scalar,
  body.vscode-light #speedup-scalar,
  body.vscode-high-contrast-light #speedup-scalar,
  body.quarto-light #speedup-scalar,
  [data-bs-theme="light"] #speedup-scalar,
  body.light-theme[data-theme="light"] #speedup-scalar {
    color-scheme: light;
  }
}
@scope (body[data-jp-theme-light="false"], body.vscode-dark, body.vscode-high-contrast:not(.vscode-high-contrast-light), body.quarto-dark, [data-bs-theme="dark"], body.dark-theme[data-theme="dark"]) {
  #speedup-scalar {
    color-scheme: dark;
  }
}
@scope (body[data-jp-theme-light="true"], body.vscode-light, body.vscode-high-contrast-light, body.quarto-light, [data-bs-theme="light"], body.light-theme[data-theme="light"]) {
  #speedup-scalar {
    color-scheme: light;
  }
}
#speedup-scalar thead, #speedup-scalar tbody, #speedup-scalar tfoot, #speedup-scalar tr, #speedup-scalar td, #speedup-scalar th { border-style: none; }
#speedup-scalar tr { background-color: transparent; }
#speedup-scalar p { margin: 0; padding: 0; }
 #speedup-scalar .gt_table { display: table; border-collapse: collapse; line-height: normal; margin-left: var(--gt-table-margin-left, auto); margin-right: var(--gt-table-margin-right, auto); color: var(--_gt-font-color-table); font-size: var(--gt-table-font-size, var(--gt-font-size, 16px)); font-weight: var(--gt-table-font-weight, normal); font-style: var(--gt-table-font-style, normal); background-color: var(--_gt-background); width: var(--gt-table-width, auto); border-top-style: var(--gt-table-border-top-style, solid); border-top-width: var(--gt-table-border-top-width, 2px); border-top-color: var(--gt-table-border-top-color, var(--_gt-border-strong)); border-right-style: var(--gt-table-border-right-style, none); border-right-width: var(--gt-table-border-right-width, 2px); border-right-color: var(--gt-table-border-right-color, var(--_gt-border)); border-bottom-style: var(--gt-table-border-bottom-style, solid); border-bottom-width: var(--gt-table-border-bottom-width, 2px); border-bottom-color: var(--gt-table-border-bottom-color, var(--_gt-border-strong)); border-left-style: var(--gt-table-border-left-style, none); border-left-width: var(--gt-table-border-left-width, 2px); border-left-color: var(--gt-table-border-left-color, var(--_gt-border)); }
 #speedup-scalar .gt_caption { padding-top: 4px; padding-bottom: 4px; }
 #speedup-scalar .gt_title { color: var(--_gt-font-color-heading); font-size: var(--gt-heading-title-font-size, 125%); font-weight: var(--gt-heading-title-font-weight, initial); padding-top: var(--gt-heading-padding, 4px); padding-bottom: var(--gt-heading-padding, 4px); padding-left: var(--gt-heading-padding-horizontal, 5px); padding-right: var(--gt-heading-padding-horizontal, 5px); border-bottom-color: var(--_gt-background); border-bottom-width: 0; }
 #speedup-scalar .gt_subtitle { color: var(--_gt-font-color-heading); font-size: var(--gt-heading-subtitle-font-size, 85%); font-weight: var(--gt-heading-subtitle-font-weight, initial); padding-top: calc(var(--gt-heading-padding, 4px) - 1px); padding-bottom: calc(var(--gt-heading-padding, 4px) + 1px); padding-left: var(--gt-heading-padding-horizontal, 5px); padding-right: var(--gt-heading-padding-horizontal, 5px); border-top-color: var(--_gt-background); border-top-width: 0; }
 #speedup-scalar .gt_heading { background-color: var(--gt-heading-background-color, var(--_gt-background)); text-align: var(--gt-heading-align, center); border-bottom-color: var(--_gt-background); border-left-style: var(--gt-heading-border-lr-style, none); border-left-width: var(--gt-heading-border-lr-width, 1px); border-left-color: var(--gt-heading-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-heading-border-lr-style, none); border-right-width: var(--gt-heading-border-lr-width, 1px); border-right-color: var(--gt-heading-border-lr-color, var(--_gt-border)); }
 #speedup-scalar .gt_bottom_border { border-bottom-style: var(--gt-heading-border-bottom-style, solid); border-bottom-width: var(--gt-heading-border-bottom-width, 2px); border-bottom-color: var(--gt-heading-border-bottom-color, var(--_gt-border)); }
 #speedup-scalar .gt_col_headings { border-top-style: var(--gt-column-labels-border-top-style, solid); border-top-width: var(--gt-column-labels-border-top-width, 2px); border-top-color: var(--gt-column-labels-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-column-labels-border-bottom-style, solid); border-bottom-width: var(--gt-column-labels-border-bottom-width, 2px); border-bottom-color: var(--gt-column-labels-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-column-labels-border-lr-style, none); border-left-width: var(--gt-column-labels-border-lr-width, 1px); border-left-color: var(--gt-column-labels-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-column-labels-border-lr-style, none); border-right-width: var(--gt-column-labels-border-lr-width, 1px); border-right-color: var(--gt-column-labels-border-lr-color, var(--_gt-border)); }
 #speedup-scalar .gt_col_heading { color: var(--_gt-font-color-column-labels); background-color: var(--gt-column-labels-background-color, var(--_gt-background)); font-size: var(--gt-column-labels-font-size, 100%); font-weight: var(--gt-column-labels-font-weight, normal); text-transform: var(--gt-column-labels-text-transform, inherit); border-left-style: var(--gt-column-labels-vlines-style, none); border-left-width: var(--gt-column-labels-vlines-width, 1px); border-left-color: var(--gt-column-labels-vlines-color, var(--_gt-border)); border-right-style: var(--gt-column-labels-vlines-style, none); border-right-width: var(--gt-column-labels-vlines-width, 1px); border-right-color: var(--gt-column-labels-vlines-color, var(--_gt-border)); vertical-align: bottom; padding-top: var(--gt-column-labels-padding, 5px); padding-bottom: calc(var(--gt-column-labels-padding, 5px) + 1px); padding-left: var(--gt-column-labels-padding-horizontal, 5px); padding-right: var(--gt-column-labels-padding-horizontal, 5px); overflow-x: hidden; }
 #speedup-scalar .gt_column_spanner_outer { color: var(--_gt-font-color-column-labels); background-color: var(--gt-column-labels-background-color, var(--_gt-background)); font-size: var(--gt-column-labels-font-size, 100%); font-weight: var(--gt-column-labels-font-weight, normal); text-transform: var(--gt-column-labels-text-transform, inherit); padding-top: 0; padding-bottom: 0; padding-left: 4px; padding-right: 4px; }
 #speedup-scalar .gt_column_spanner_outer:first-child { padding-left: 0; }
 #speedup-scalar .gt_column_spanner_outer:last-child { padding-right: 0; }
 #speedup-scalar .gt_column_spanner { border-bottom-style: var(--gt-column-labels-border-bottom-style, solid); border-bottom-width: var(--gt-column-labels-border-bottom-width, 2px); border-bottom-color: var(--gt-column-labels-border-bottom-color, var(--_gt-border)); vertical-align: bottom; padding-top: var(--gt-column-labels-padding, 5px); padding-bottom: var(--gt-column-labels-padding, 5px); overflow-x: hidden; display: inline-block; width: 100%; }
 #speedup-scalar .gt_spanner_row { border-bottom-style: hidden; }
 #speedup-scalar .gt_group_heading { padding-top: var(--gt-row-group-padding, 8px); padding-bottom: var(--gt-row-group-padding, 8px); padding-left: var(--gt-row-group-padding-horizontal, 5px); padding-right: var(--gt-row-group-padding-horizontal, 5px); color: var(--_gt-font-color-row-group); background-color: var(--gt-row-group-background-color, var(--_gt-background)); font-size: var(--gt-row-group-font-size, 100%); font-weight: var(--gt-row-group-font-weight, initial); text-transform: var(--gt-row-group-text-transform, inherit); border-top-style: var(--gt-row-group-border-top-style, solid); border-top-width: var(--gt-row-group-border-top-width, 2px); border-top-color: var(--gt-row-group-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-row-group-border-bottom-style, solid); border-bottom-width: var(--gt-row-group-border-bottom-width, 2px); border-bottom-color: var(--gt-row-group-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-row-group-border-left-style, none); border-left-width: var(--gt-row-group-border-left-width, 1px); border-left-color: var(--gt-row-group-border-left-color, var(--_gt-border)); border-right-style: var(--gt-row-group-border-right-style, none); border-right-width: var(--gt-row-group-border-right-width, 1px); border-right-color: var(--gt-row-group-border-right-color, var(--_gt-border)); vertical-align: middle; text-align: left; }
 #speedup-scalar .gt_empty_group_heading { padding: 0.5px; color: var(--_gt-font-color-row-group); background-color: var(--gt-row-group-background-color, var(--_gt-background)); font-size: var(--gt-row-group-font-size, 100%); font-weight: var(--gt-row-group-font-weight, initial); border-top-style: var(--gt-row-group-border-top-style, solid); border-top-width: var(--gt-row-group-border-top-width, 2px); border-top-color: var(--gt-row-group-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-row-group-border-bottom-style, solid); border-bottom-width: var(--gt-row-group-border-bottom-width, 2px); border-bottom-color: var(--gt-row-group-border-bottom-color, var(--_gt-border)); vertical-align: middle; }
 #speedup-scalar .gt_from_md> :first-child { margin-top: 0; }
 #speedup-scalar .gt_from_md> :last-child { margin-bottom: 0; }
 #speedup-scalar .gt_row { padding-top: var(--gt-data-row-padding, 8px); padding-bottom: var(--gt-data-row-padding, 8px); padding-left: var(--gt-data-row-padding-horizontal, 5px); padding-right: var(--gt-data-row-padding-horizontal, 5px); margin: 10px; border-top-style: var(--gt-table-body-hlines-style, solid); border-top-width: var(--gt-table-body-hlines-width, 1px); border-top-color: var(--gt-table-body-hlines-color, var(--_gt-border)); border-left-style: var(--gt-table-body-vlines-style, none); border-left-width: var(--gt-table-body-vlines-width, 1px); border-left-color: var(--gt-table-body-vlines-color, var(--_gt-border)); border-right-style: var(--gt-table-body-vlines-style, none); border-right-width: var(--gt-table-body-vlines-width, 1px); border-right-color: var(--gt-table-body-vlines-color, var(--_gt-border)); vertical-align: middle; overflow-x: hidden; }
 #speedup-scalar .gt_stub { color: var(--_gt-font-color-stub); background-color: var(--gt-stub-background-color, var(--_gt-background)); font-size: var(--gt-stub-font-size, 100%); font-weight: var(--gt-stub-font-weight, initial); text-transform: var(--gt-stub-text-transform, inherit); border-right-style: var(--gt-stub-border-style, solid); border-right-width: var(--gt-stub-border-width, 2px); border-right-color: var(--gt-stub-border-color, var(--_gt-border)); padding-left: var(--gt-data-row-padding-horizontal, 5px); padding-right: var(--gt-data-row-padding-horizontal, 5px); }
 #speedup-scalar .gt_indent_1 { text-indent: var(--gt-stub-indent-length, 5px); }
 #speedup-scalar .gt_indent_2 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 2); }
 #speedup-scalar .gt_indent_3 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 3); }
 #speedup-scalar .gt_indent_4 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 4); }
 #speedup-scalar .gt_indent_5 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 5); }
 #speedup-scalar .gt_stub_row_group { color: var(--_gt-font-color-stub-row-group); background-color: var(--gt-stub-row-group-background-color, var(--_gt-background)); font-size: var(--gt-stub-row-group-font-size, 100%); font-weight: var(--gt-stub-row-group-font-weight, initial); text-transform: var(--gt-stub-row-group-text-transform, inherit); border-right-style: var(--gt-stub-row-group-border-style, solid); border-right-width: var(--gt-stub-row-group-border-width, 2px); border-right-color: var(--gt-stub-row-group-border-color, var(--_gt-border)); padding-left: var(--gt-row-group-padding-horizontal, 5px); padding-right: var(--gt-row-group-padding-horizontal, 5px); vertical-align: top; }
 #speedup-scalar .gt_row_group_first td { border-top-width: var(--gt-row-group-border-top-width, 2px); }
 #speedup-scalar .gt_row_group_first th { border-top-width: var(--gt-row-group-border-top-width, 2px); }
 #speedup-scalar .gt_striped { color: var(--_gt-font-color-row-striping); background-color: var(--gt-row-striping-background-color, var(--_gt-stripe)); }
 #speedup-scalar .gt_table_body { border-top-style: var(--gt-table-body-border-top-style, solid); border-top-width: var(--gt-table-body-border-top-width, 2px); border-top-color: var(--gt-table-body-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-table-body-border-bottom-style, solid); border-bottom-width: var(--gt-table-body-border-bottom-width, 2px); border-bottom-color: var(--gt-table-body-border-bottom-color, var(--_gt-border)); }
 #speedup-scalar .gt_summary_row { color: var(--_gt-font-color-summary-row); background-color: var(--gt-summary-row-background-color, var(--_gt-background)); text-transform: var(--gt-summary-row-text-transform, inherit); padding-top: var(--gt-summary-row-padding, 8px); padding-bottom: var(--gt-summary-row-padding, 8px); padding-left: var(--gt-summary-row-padding-horizontal, 5px); padding-right: var(--gt-summary-row-padding-horizontal, 5px); }
 #speedup-scalar .gt_first_summary_row { border-top-style: var(--gt-summary-row-border-style, solid); border-top-width: var(--gt-summary-row-border-width, 2px); border-top-color: var(--gt-summary-row-border-color, var(--_gt-border)); }
 #speedup-scalar .gt_last_summary_row_top { border-bottom-style: var(--gt-summary-row-border-style, solid); border-bottom-width: var(--gt-summary-row-border-width, 2px); border-bottom-color: var(--gt-summary-row-border-color, var(--_gt-border)); }
 #speedup-scalar .gt_grand_summary_row { color: var(--_gt-font-color-grand-summary-row); background-color: var(--gt-grand-summary-row-background-color, var(--_gt-background)); text-transform: var(--gt-grand-summary-row-text-transform, inherit); padding-top: var(--gt-grand-summary-row-padding, 8px); padding-bottom: var(--gt-grand-summary-row-padding, 8px); padding-left: var(--gt-grand-summary-row-padding-horizontal, 5px); padding-right: var(--gt-grand-summary-row-padding-horizontal, 5px); }
 #speedup-scalar .gt_first_grand_summary_row_bottom { border-top-style: var(--gt-grand-summary-row-border-style, double); border-top-width: var(--gt-grand-summary-row-border-width, 6px); border-top-color: var(--gt-grand-summary-row-border-color, var(--_gt-border)); }
 #speedup-scalar .gt_last_grand_summary_row_top { border-bottom-style: var(--gt-grand-summary-row-border-style, double); border-bottom-width: var(--gt-grand-summary-row-border-width, 6px); border-bottom-color: var(--gt-grand-summary-row-border-color, var(--_gt-border)); }
 #speedup-scalar .gt_sourcenotes { color: var(--_gt-font-color-source-notes); background-color: var(--gt-source-notes-background-color, var(--_gt-background)); border-bottom-style: var(--gt-source-notes-border-bottom-style, none); border-bottom-width: var(--gt-source-notes-border-bottom-width, 2px); border-bottom-color: var(--gt-source-notes-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-source-notes-border-lr-style, none); border-left-width: var(--gt-source-notes-border-lr-width, 2px); border-left-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-source-notes-border-lr-style, none); border-right-width: var(--gt-source-notes-border-lr-width, 2px); border-right-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); }
 #speedup-scalar .gt_sourcenote { font-size: var(--gt-source-notes-font-size, 90%); padding-top: var(--gt-source-notes-padding, 4px); padding-bottom: var(--gt-source-notes-padding, 4px); padding-left: var(--gt-source-notes-padding-horizontal, 5px); padding-right: var(--gt-source-notes-padding-horizontal, 5px); text-align: left; }
 #speedup-scalar .gt_left { text-align: left; }
 #speedup-scalar .gt_center { text-align: center; }
 #speedup-scalar .gt_right { text-align: right; font-variant-numeric: tabular-nums; }
 #speedup-scalar .gt_font_normal { font-weight: normal; }
 #speedup-scalar .gt_font_bold { font-weight: bold; }
 #speedup-scalar .gt_font_italic { font-style: italic; }
 #speedup-scalar .gt_super { font-size: 65%; }
 #speedup-scalar .gt_footnotes { color: var(--_gt-font-color-footnotes); background-color: var(--gt-footnotes-background-color, var(--_gt-background)); border-bottom-style: none; border-bottom-width: 2px; border-bottom-color: #D3D3D3; border-left-style: none; border-left-width: 2px; border-left-color: #D3D3D3; border-right-style: none; border-right-width: 2px; border-right-color: #D3D3D3; }
 #speedup-scalar .gt_footnote { margin: 0px; font-size: 90%; padding-top: 4px; padding-bottom: 4px; padding-left: 5px; padding-right: 5px; }
 #speedup-scalar .gt_sourcenotes { color: var(--_gt-font-color-source-notes); background-color: var(--gt-source-notes-background-color, var(--_gt-background)); border-bottom-style: var(--gt-source-notes-border-bottom-style, none); border-bottom-width: var(--gt-source-notes-border-bottom-width, 2px); border-bottom-color: var(--gt-source-notes-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-source-notes-border-lr-style, none); border-left-width: var(--gt-source-notes-border-lr-width, 2px); border-left-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-source-notes-border-lr-style, none); border-right-width: var(--gt-source-notes-border-lr-width, 2px); border-right-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); }
 #speedup-scalar .gt_sourcenote { font-size: var(--gt-source-notes-font-size, 90%); padding-top: var(--gt-source-notes-padding, 4px); padding-bottom: var(--gt-source-notes-padding, 4px); padding-left: var(--gt-source-notes-padding-horizontal, 5px); padding-right: var(--gt-source-notes-padding-horizontal, 5px); text-align: left; }
 #speedup-scalar .gt_footnote_marks { font-size: 75%; vertical-align: 0.4em; position: initial; }
 #speedup-scalar .gt_asterisk { font-size: 100%; vertical-align: 0; }
 #speedup-scalar .gt_table a { color: inherit; font-weight: inherit; text-decoration: underline; text-underline-position: under; text-underline-offset: auto; }
</style>
<table class="gt_table" aria-labelledby="speedup-scalar-title" aria-describedby="speedup-scalar-subtitle" data-quarto-disable-processing="false" data-quarto-bootstrap="false">
<thead>
  <tr class="gt_heading">
    <td colspan="18" class="gt_heading gt_title gt_font_normal" id="speedup-scalar-title"><strong>scalar</strong> regime</td>
  </tr>
  <tr class="gt_heading">
    <td colspan="18" class="gt_heading gt_subtitle gt_font_normal gt_bottom_border" id="speedup-scalar-subtitle">speedup vs scipy at each row count</td>
  </tr>
<tr class="gt_col_headings gt_spanner_row">
  <th class="gt_col_heading gt_columns_bottom_border gt_left" rowspan="2" colspan="2" scope="colgroup"></th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="6" scope="colgroup" id="speedup-scalar-density-and-probabilities">
    <span class="gt_column_spanner">density and probabilities</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="2" scope="colgroup" id="speedup-scalar-quantiles">
    <span class="gt_column_spanner">quantiles</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="4" scope="colgroup" id="speedup-scalar-sampling">
    <span class="gt_column_spanner">sampling</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="4" scope="colgroup" id="speedup-scalar-moments">
    <span class="gt_column_spanner">moments</span>
  </th>
</tr>
<tr class="gt_col_headings">
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-pdf-pmf">pdf/pmf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-log_pdf-log_pmf">log_pdf/log_pmf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-cdf">cdf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-log_cdf">log_cdf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-sf">sf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-log_sf">log_sf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-ppf">ppf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-isf">isf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-sample">sample</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-samples-5">samples ×5</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-samples-10">samples ×10</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-samples-20">samples ×20</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-mean">mean</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-variance">variance</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-std">std</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-scalar-entropy">entropy</th>
</tr>
</thead>
<tbody class="gt_table_body">
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-bernoulli">bernoulli</th>
    <th scope="row" id="speedup-scalar-stub-1" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.52×</td>
    <td style="color: #000000; background-color: #fffffe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">0.98×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.089×</td>
    <td style="color: #000000; background-color: #ffd7b0;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.086×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.088×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-scalar-bernoulli speedup-scalar-stub-1 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.088×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-2" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #b0d3fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">27×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.094×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.088×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.089×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-bernoulli speedup-scalar-stub-2 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.09×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-3" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #95c6fd;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">71×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #aed2fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">29×</td>
    <td style="color: #000000; background-color: #acd1fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">31×</td>
    <td style="color: #000000; background-color: #b2d4fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">25×</td>
    <td style="color: #000000; background-color: #b1d3fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">26×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #8fbefb;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">96×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #b0d3fe;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">26×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.092×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.085×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.083×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-scalar-bernoulli speedup-scalar-stub-3 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.087×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-beta">beta</th>
    <th scope="row" id="speedup-scalar-stub-4" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #ecf3ff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #ffdfbf;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.14×</td>
    <td style="color: #000000; background-color: #ffdfbe;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.14×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #fff9f2;" headers="speedup-scalar-beta speedup-scalar-stub-4 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.68×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-5" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #9ecafd;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">52×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #9ecafd;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">51×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">7.4×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #ffdfc0;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.14×</td>
    <td style="color: #000000; background-color: #ffdfbe;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.14×</td>
    <td style="color: #000000; background-color: #ffdebc;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #fff9f3;" headers="speedup-scalar-beta speedup-scalar-stub-5 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.7×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-6" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #9ac8fd;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">59×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #9bc9fd;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">58×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">7.3×</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #ffe0c1;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.15×</td>
    <td style="color: #000000; background-color: #ffdfbf;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.14×</td>
    <td style="color: #000000; background-color: #ffdebc;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-scalar-beta speedup-scalar-stub-6 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.73×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-binomial">binomial</th>
    <th scope="row" id="speedup-scalar-stub-7" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #fffaf6;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.76×</td>
    <td style="color: #000000; background-color: #f3f7ff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.095×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.095×</td>
    <td style="color: #000000; background-color: #ffe3c7;" headers="speedup-scalar-binomial speedup-scalar-stub-7 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.18×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-8" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.099×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.099×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-scalar-binomial speedup-scalar-stub-8 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-9" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #ecf3ff;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.098×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.099×</td>
    <td style="color: #000000; background-color: #ffe4c9;" headers="speedup-scalar-binomial speedup-scalar-stub-9 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.19×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-cauchy">cauchy</th>
    <th scope="row" id="speedup-scalar-stub-10" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">0.52×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">0.89×</td>
    <td style="color: #000000; background-color: #eff6ff;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.79×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-scalar-cauchy speedup-scalar-stub-10 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.057×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-11" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">9.9×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">9.9×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">9.8×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-11 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-12" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">8.9×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">9.7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-scalar-cauchy speedup-scalar-stub-12 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.059×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-chi">chi</th>
    <th scope="row" id="speedup-scalar-stub-13" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #fffaf4;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.72×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #ffe1c3;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.16×</td>
    <td style="color: #000000; background-color: #ffe3c7;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.18×</td>
    <td style="color: #000000; background-color: #ffe3c6;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.17×</td>
    <td style="color: #000000; background-color: #ffe7cf;" headers="speedup-scalar-chi speedup-scalar-stub-13 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.23×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-14" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d9e8ff;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #b9d7fe;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #b9d8fe;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #ffe3c7;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.18×</td>
    <td style="color: #000000; background-color: #ffe2c6;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.17×</td>
    <td style="color: #000000; background-color: #ffe3c6;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.17×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-scalar-chi speedup-scalar-stub-14 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.24×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-15" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">8.5×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #ffe2c6;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.17×</td>
    <td style="color: #000000; background-color: #ffe2c5;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.17×</td>
    <td style="color: #000000; background-color: #ffe2c5;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.17×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-scalar-chi speedup-scalar-stub-15 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.24×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-chisquared">chisquared</th>
    <th scope="row" id="speedup-scalar-stub-16" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f4f9ff;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">9.7×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">9.6×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #fff8f0;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.64×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.089×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.09×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-scalar-chisquared speedup-scalar-stub-16 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.22×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-17" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.095×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #ffe8d0;" headers="speedup-scalar-chisquared speedup-scalar-stub-17 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.23×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-18" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #bbd9fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.095×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.094×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.092×</td>
    <td style="color: #000000; background-color: #ffe7ce;" headers="speedup-scalar-chisquared speedup-scalar-stub-18 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.23×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-discrete_uniform">discrete_uniform</th>
    <th scope="row" id="speedup-scalar-stub-19" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">0.73×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">0.92×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffeddc;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">0.34×</td>
    <td style="color: #000000; background-color: #fff7ee;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">0.6×</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-19 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.11×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-20" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #fffffe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.98×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #e8f2ff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #ffdbb7;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdcb8;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-20 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.11×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-21" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #b9d7fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #b2d4fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">24×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #b9d7fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #ffdcb8;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-scalar-discrete_uniform speedup-scalar-stub-21 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.11×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-exponential">exponential</th>
    <th scope="row" id="speedup-scalar-stub-22" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">0.64×</td>
    <td style="color: #000000; background-color: #fff8f2;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">0.67×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">0.87×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #fff9f2;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">0.68×</td>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">0.51×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">0.94×</td>
    <td style="color: #000000; background-color: #fffcfa;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #ffedda;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.32×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.078×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.082×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-scalar-exponential speedup-scalar-stub-22 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.06×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-23" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.079×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-scalar-exponential speedup-scalar-stub-23 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.063×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-24" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #c1dcfe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.083×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.079×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.079×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-scalar-exponential speedup-scalar-stub-24 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.063×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-gamma">gamma</th>
    <th scope="row" id="speedup-scalar-stub-25" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.09×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.092×</td>
    <td style="color: #000000; background-color: #ffe7ce;" headers="speedup-scalar-gamma speedup-scalar-stub-25 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.23×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-26" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #a8cffe;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">36×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #a8cffe;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">36×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.096×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.089×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.094×</td>
    <td style="color: #000000; background-color: #ffe8d0;" headers="speedup-scalar-gamma speedup-scalar-stub-26 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.24×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-27" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #bfdbfe;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #a5cdfd;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">40×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #a5cdfd;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">41×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.4×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.094×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.092×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-scalar-gamma speedup-scalar-stub-27 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.22×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-geometric">geometric</th>
    <th scope="row" id="speedup-scalar-stub-28" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fffffe;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">0.98×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">0.81×</td>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fffbf6;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">0.76×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdcba;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-geometric speedup-scalar-stub-28 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.077×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-29" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">9.3×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #ffdebd;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdcba;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-geometric speedup-scalar-stub-29 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.082×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-30" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c1dcfe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #b2d4fe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">25×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #b3d4fe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">24×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #ffdebc;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdebc;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-geometric speedup-scalar-stub-30 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.083×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-gumbel">gumbel</th>
    <th scope="row" id="speedup-scalar-stub-31" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffbf8;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">0.8×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">0.94×</td>
    <td style="color: #000000; background-color: #fffdfa;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">0.87×</td>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">0.82×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">0.93×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.57×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.076×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-scalar-gumbel speedup-scalar-stub-31 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.057×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-32" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d2e4fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.081×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.085×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.082×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-scalar-gumbel speedup-scalar-stub-32 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.058×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-33" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">9.3×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #d2e4fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.082×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-gumbel speedup-scalar-stub-33 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-inversegamma">inversegamma</th>
    <th scope="row" id="speedup-scalar-stub-34" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #a3ccfd;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">44×</td>
    <td style="color: #000000; background-color: #92c4fd;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">79×</td>
    <td style="color: #000000; background-color: #ffe7cf;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.23×</td>
    <td style="color: #000000; background-color: #ffe8d0;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.24×</td>
    <td style="color: #000000; background-color: #ffe8d0;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.23×</td>
    <td style="color: #000000; background-color: #ffe7ce;" headers="speedup-scalar-inversegamma speedup-scalar-stub-34 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.22×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-35" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #a9cffe;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">35×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #abd0fe;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">32×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #9bc8fd;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">58×</td>
    <td style="color: #000000; background-color: #8bb9fa;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">118×</td>
    <td style="color: #000000; background-color: #85aef7;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">168×</td>
    <td style="color: #000000; background-color: #80a7f5;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">215×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.25×</td>
    <td style="color: #000000; background-color: #ffe8d0;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.24×</td>
    <td style="color: #000000; background-color: #ffe8d0;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.24×</td>
    <td style="color: #000000; background-color: #ffe7cf;" headers="speedup-scalar-inversegamma speedup-scalar-stub-35 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.23×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-36" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">9.9×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #a5cefd;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">40×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #a9cffe;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">34×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #8ebdfb;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">100×</td>
    <td style="color: #000000; background-color: #81aaf5;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">198×</td>
    <td style="color: #000000; background-color: #81a9f5;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">201×</td>
    <td style="color: #000000; background-color: #7fa6f4;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">223×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.25×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.24×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.25×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-scalar-inversegamma speedup-scalar-stub-36 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.24×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-laplace">laplace</th>
    <th scope="row" id="speedup-scalar-stub-37" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff9f3;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">0.69×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #ffd5ac;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.076×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.075×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.076×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-scalar-laplace speedup-scalar-stub-37 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.061×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-38" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">8.5×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.078×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-scalar-laplace speedup-scalar-stub-38 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.065×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-39" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #bfdbfe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.075×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-scalar-laplace speedup-scalar-stub-39 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.064×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-lognormal">lognormal</th>
    <th scope="row" id="speedup-scalar-stub-40" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #fff1e4;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.43×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.059×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.063×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-lognormal speedup-scalar-stub-40 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-41" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.057×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.062×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-lognormal speedup-scalar-stub-41 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.073×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-42" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.058×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.062×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-lognormal speedup-scalar-stub-42 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-negativebinomial">negativebinomial</th>
    <th scope="row" id="speedup-scalar-stub-43" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.3×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.096×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-43 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-44" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">9.6×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-44 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-45" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">8.5×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">7.3×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">9.3×</td>
    <td style="color: #000000; background-color: #cae1fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">9.4×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">9.7×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-negativebinomial speedup-scalar-stub-45 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-normal">normal</th>
    <th scope="row" id="speedup-scalar-stub-46" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffaf4;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">0.72×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">0.74×</td>
    <td style="color: #000000; background-color: #fffefe;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">0.97×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">0.92×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #ffecda;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.32×</td>
    <td style="color: #000000; background-color: #fff5eb;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">0.54×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #ffd5ac;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.076×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.075×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.073×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-scalar-normal speedup-scalar-stub-46 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.058×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-47" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">8.1×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.074×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.075×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.076×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-normal speedup-scalar-stub-47 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-48" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">8.9×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #ffd5ac;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.076×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-scalar-normal speedup-scalar-stub-48 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.059×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-pareto">pareto</th>
    <th scope="row" id="speedup-scalar-stub-49" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">0.94×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fffcfa;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">0.99×</td>
    <td style="color: #000000; background-color: #fffffe;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">0.98×</td>
    <td style="color: #000000; background-color: #fff7ee;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.6×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd4a8;" headers="speedup-scalar-pareto speedup-scalar-stub-49 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.068×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-50" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #ffdcb8;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd4a9;" headers="speedup-scalar-pareto speedup-scalar-stub-50 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.07×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-51" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #c3dcfe;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #abd0fe;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">33×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd4a9;" headers="speedup-scalar-pareto speedup-scalar-stub-51 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.069×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-poisson">poisson</th>
    <th scope="row" id="speedup-scalar-stub-52" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">8.1×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #fff6ec;" headers="speedup-scalar-poisson speedup-scalar-stub-52 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.57×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-53" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c5ddfe;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #a3cdfd;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">43×</td>
    <td style="color: #000000; background-color: #a4cdfd;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">42×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c1dcfe;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.22×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-scalar-poisson speedup-scalar-stub-53 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.58×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-54" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #add1fe;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">30×</td>
    <td style="color: #000000; background-color: #a5cefd;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">40×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #a2ccfd;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">45×</td>
    <td style="color: #000000; background-color: #a2ccfd;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">45×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #c3ddfe;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #fff7ee;" headers="speedup-scalar-poisson speedup-scalar-stub-54 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.6×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-studentst">studentst</th>
    <th scope="row" id="speedup-scalar-stub-55" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #fffbf8;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.81×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #ffeede;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.36×</td>
    <td style="color: #000000; background-color: #ffeede;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.36×</td>
    <td style="color: #000000; background-color: #ffeedc;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.35×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-scalar-studentst speedup-scalar-stub-55 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.19×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-56" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">9.2×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">9.2×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #ffefde;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.37×</td>
    <td style="color: #000000; background-color: #ffeedd;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.35×</td>
    <td style="color: #000000; background-color: #ffefde;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.37×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-scalar-studentst speedup-scalar-stub-56 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-57" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">9.7×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">9.6×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d2e4fe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #ffeede;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.36×</td>
    <td style="color: #000000; background-color: #ffeedd;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.36×</td>
    <td style="color: #000000; background-color: #ffefde;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.37×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-scalar-studentst speedup-scalar-stub-57 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.21×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-triangular">triangular</th>
    <th scope="row" id="speedup-scalar-stub-58" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">0.79×</td>
    <td style="color: #000000; background-color: #fffcf9;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">0.84×</td>
    <td style="color: #000000; background-color: #fff0e1;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.4×</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">0.92×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #ffdcb8;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.09×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-triangular speedup-scalar-stub-58 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.076×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-59" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #c5ddfe;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.092×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-triangular speedup-scalar-stub-59 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.078×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-60" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #a4cdfd;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">42×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #add1fe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">30×</td>
    <td style="color: #000000; background-color: #b0d3fe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">27×</td>
    <td style="color: #000000; background-color: #aed2fe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">29×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">27×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">9.8×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #c5ddfe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #ffdbb7;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.091×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-triangular speedup-scalar-stub-60 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.074×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-uniform">uniform</th>
    <th scope="row" id="speedup-scalar-stub-61" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff5ec;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">0.55×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">0.93×</td>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">0.5×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #fff5eb;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">0.54×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #fff7ef;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">0.61×</td>
    <td style="color: #000000; background-color: #fff8f0;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">0.64×</td>
    <td style="color: #000000; background-color: #ffecda;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.32×</td>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">0.51×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.082×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-scalar-uniform speedup-scalar-stub-61 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.061×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-62" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #d9e8ff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">9.8×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">9.2×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.076×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.075×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-scalar-uniform speedup-scalar-stub-62 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.065×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-63" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #cae1fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">9.4×</td>
    <td style="color: #000000; background-color: #bbd9fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">9.2×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">9.3×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.081×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-scalar-uniform speedup-scalar-stub-63 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.065×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-scalar-weibull">weibull</th>
    <th scope="row" id="speedup-scalar-stub-64" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f9fcff;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">0.89×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">0.78×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.094×</td>
    <td style="color: #000000; background-color: #ffdebd;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-scalar-weibull speedup-scalar-stub-64 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.064×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-65" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #d2e4fe;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #ffdab6;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdebd;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffdebd;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-scalar-weibull speedup-scalar-stub-65 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.066×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-scalar-stub-66" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-density-and-probabilities speedup-scalar-pdf-pmf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-density-and-probabilities speedup-scalar-log_pdf-log_pmf" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-density-and-probabilities speedup-scalar-cdf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-density-and-probabilities speedup-scalar-log_cdf" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-density-and-probabilities speedup-scalar-sf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-density-and-probabilities speedup-scalar-log_sf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-quantiles speedup-scalar-ppf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-quantiles speedup-scalar-isf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-sampling speedup-scalar-sample" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-sampling speedup-scalar-samples-5" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-sampling speedup-scalar-samples-10" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-sampling speedup-scalar-samples-20" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-moments speedup-scalar-mean" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdebd;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-moments speedup-scalar-variance" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffdebd;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-moments speedup-scalar-std" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffd4a8;" headers="speedup-scalar-weibull speedup-scalar-stub-66 speedup-scalar-moments speedup-scalar-entropy" class="gt_row gt_center">0.068×</td>
  </tr>
</tbody>
<tfoot><tr class="gt_sourcenotes"><td class="gt_sourcenote" colspan="18"><span class="gt_from_md">– marks a cell that was not measured (a moment the distribution does not define) or that was left out after a failed check.</span></td></tr></tfoot>
</table>
</div>

</details>

<details>
<summary>Every cell in the <strong>broadcast</strong> regime</summary>

<div id="speedup-broadcast" style="padding-left:0px;padding-right:0px;padding-top:10px;padding-bottom:10px;overflow-x:auto;overflow-y:auto;width:auto;height:auto;">
<style>
#speedup-broadcast table {
          font-family: var(--gt-font-family, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Helvetica Neue', 'Fira Sans', 'Droid Sans', Arial, sans-serif);
          -webkit-font-smoothing: antialiased;
          -moz-osx-font-smoothing: grayscale;
        }
#speedup-broadcast {
  --_gt-background: var(--gt-table-background-color, var(--gt-color-background, #FFFFFF));
  --_gt-border: var(--gt-color-border, #D3D3D3);
  --_gt-border-strong: var(--gt-color-border-strong, #A8A8A8);
  --_gt-stripe: var(--gt-color-stripe, #F4F4F4);
  --_gt-text-dark: var(--gt-table-font-color, var(--gt-color-foreground, #333333));
  --_gt-text-light: var(--gt-table-font-color-light, #FFFFFF);
  --_gt-font-color-table: var(--_gt-text-dark);
  --_gt-font-color-heading: var(--_gt-text-dark);
  --_gt-font-color-column-labels: var(--_gt-text-dark);
  --_gt-font-color-row-group: var(--_gt-text-dark);
  --_gt-font-color-stub: var(--_gt-text-dark);
  --_gt-font-color-stub-row-group: var(--_gt-text-dark);
  --_gt-font-color-summary-row: var(--_gt-text-dark);
  --_gt-font-color-grand-summary-row: var(--_gt-text-dark);
  --_gt-font-color-footnotes: var(--_gt-text-dark);
  --_gt-font-color-source-notes: var(--_gt-text-dark);
  --_gt-font-color-row-striping: var(--_gt-text-dark);
  --gt-table-font-size: 13px;
  --gt-heading-padding-horizontal: 2px;
  --gt-column-labels-padding-horizontal: 2px;
  --gt-row-group-padding-horizontal: 2px;
  --gt-data-row-padding: 2px;
  --gt-data-row-padding-horizontal: 2px;
  --gt-source-notes-padding-horizontal: 2px;
}
@supports (color: light-dark(#000, #fff)) {
  #speedup-broadcast {
    --_gt-background: light-dark(var(--gt-table-background-color, var(--gt-color-background, #FFFFFF)), var(--gt-table-background-color, var(--gt-color-background, #1E1E1E)));
    --_gt-border: light-dark(var(--gt-color-border, #D3D3D3), var(--gt-color-border, #4A4A4A));
    --_gt-border-strong: light-dark(var(--gt-color-border-strong, #A8A8A8), var(--gt-color-border-strong, #6E6E6E));
    --_gt-stripe: light-dark(var(--gt-color-stripe, #F4F4F4), var(--gt-color-stripe, #2A2A2A));
    --_gt-text-dark: light-dark(var(--gt-table-font-color, var(--gt-color-foreground, #333333)), var(--gt-table-font-color, #333333));
    --_gt-text-light: light-dark(var(--gt-table-font-color-light, #FFFFFF), var(--gt-table-font-color-light, var(--gt-color-foreground, #E0E0E0)));
    --_gt-font-color-table: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-heading: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-column-labels: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-row-group: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-stub: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-stub-row-group: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-summary-row: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-grand-summary-row: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-footnotes: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-source-notes: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
    --_gt-font-color-row-striping: light-dark(var(--_gt-text-dark), var(--_gt-text-light));
  }
}
@layer {
  body[data-jp-theme-light="false"] #speedup-broadcast,
  body.vscode-dark #speedup-broadcast,
  body.vscode-high-contrast:not(.vscode-high-contrast-light) #speedup-broadcast,
  body.quarto-dark #speedup-broadcast,
  [data-bs-theme="dark"] #speedup-broadcast,
  body.dark-theme[data-theme="dark"] #speedup-broadcast {
    color-scheme: dark;
  }
  body[data-jp-theme-light="true"] #speedup-broadcast,
  body.vscode-light #speedup-broadcast,
  body.vscode-high-contrast-light #speedup-broadcast,
  body.quarto-light #speedup-broadcast,
  [data-bs-theme="light"] #speedup-broadcast,
  body.light-theme[data-theme="light"] #speedup-broadcast {
    color-scheme: light;
  }
}
@scope (body[data-jp-theme-light="false"], body.vscode-dark, body.vscode-high-contrast:not(.vscode-high-contrast-light), body.quarto-dark, [data-bs-theme="dark"], body.dark-theme[data-theme="dark"]) {
  #speedup-broadcast {
    color-scheme: dark;
  }
}
@scope (body[data-jp-theme-light="true"], body.vscode-light, body.vscode-high-contrast-light, body.quarto-light, [data-bs-theme="light"], body.light-theme[data-theme="light"]) {
  #speedup-broadcast {
    color-scheme: light;
  }
}
#speedup-broadcast thead, #speedup-broadcast tbody, #speedup-broadcast tfoot, #speedup-broadcast tr, #speedup-broadcast td, #speedup-broadcast th { border-style: none; }
#speedup-broadcast tr { background-color: transparent; }
#speedup-broadcast p { margin: 0; padding: 0; }
 #speedup-broadcast .gt_table { display: table; border-collapse: collapse; line-height: normal; margin-left: var(--gt-table-margin-left, auto); margin-right: var(--gt-table-margin-right, auto); color: var(--_gt-font-color-table); font-size: var(--gt-table-font-size, var(--gt-font-size, 16px)); font-weight: var(--gt-table-font-weight, normal); font-style: var(--gt-table-font-style, normal); background-color: var(--_gt-background); width: var(--gt-table-width, auto); border-top-style: var(--gt-table-border-top-style, solid); border-top-width: var(--gt-table-border-top-width, 2px); border-top-color: var(--gt-table-border-top-color, var(--_gt-border-strong)); border-right-style: var(--gt-table-border-right-style, none); border-right-width: var(--gt-table-border-right-width, 2px); border-right-color: var(--gt-table-border-right-color, var(--_gt-border)); border-bottom-style: var(--gt-table-border-bottom-style, solid); border-bottom-width: var(--gt-table-border-bottom-width, 2px); border-bottom-color: var(--gt-table-border-bottom-color, var(--_gt-border-strong)); border-left-style: var(--gt-table-border-left-style, none); border-left-width: var(--gt-table-border-left-width, 2px); border-left-color: var(--gt-table-border-left-color, var(--_gt-border)); }
 #speedup-broadcast .gt_caption { padding-top: 4px; padding-bottom: 4px; }
 #speedup-broadcast .gt_title { color: var(--_gt-font-color-heading); font-size: var(--gt-heading-title-font-size, 125%); font-weight: var(--gt-heading-title-font-weight, initial); padding-top: var(--gt-heading-padding, 4px); padding-bottom: var(--gt-heading-padding, 4px); padding-left: var(--gt-heading-padding-horizontal, 5px); padding-right: var(--gt-heading-padding-horizontal, 5px); border-bottom-color: var(--_gt-background); border-bottom-width: 0; }
 #speedup-broadcast .gt_subtitle { color: var(--_gt-font-color-heading); font-size: var(--gt-heading-subtitle-font-size, 85%); font-weight: var(--gt-heading-subtitle-font-weight, initial); padding-top: calc(var(--gt-heading-padding, 4px) - 1px); padding-bottom: calc(var(--gt-heading-padding, 4px) + 1px); padding-left: var(--gt-heading-padding-horizontal, 5px); padding-right: var(--gt-heading-padding-horizontal, 5px); border-top-color: var(--_gt-background); border-top-width: 0; }
 #speedup-broadcast .gt_heading { background-color: var(--gt-heading-background-color, var(--_gt-background)); text-align: var(--gt-heading-align, center); border-bottom-color: var(--_gt-background); border-left-style: var(--gt-heading-border-lr-style, none); border-left-width: var(--gt-heading-border-lr-width, 1px); border-left-color: var(--gt-heading-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-heading-border-lr-style, none); border-right-width: var(--gt-heading-border-lr-width, 1px); border-right-color: var(--gt-heading-border-lr-color, var(--_gt-border)); }
 #speedup-broadcast .gt_bottom_border { border-bottom-style: var(--gt-heading-border-bottom-style, solid); border-bottom-width: var(--gt-heading-border-bottom-width, 2px); border-bottom-color: var(--gt-heading-border-bottom-color, var(--_gt-border)); }
 #speedup-broadcast .gt_col_headings { border-top-style: var(--gt-column-labels-border-top-style, solid); border-top-width: var(--gt-column-labels-border-top-width, 2px); border-top-color: var(--gt-column-labels-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-column-labels-border-bottom-style, solid); border-bottom-width: var(--gt-column-labels-border-bottom-width, 2px); border-bottom-color: var(--gt-column-labels-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-column-labels-border-lr-style, none); border-left-width: var(--gt-column-labels-border-lr-width, 1px); border-left-color: var(--gt-column-labels-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-column-labels-border-lr-style, none); border-right-width: var(--gt-column-labels-border-lr-width, 1px); border-right-color: var(--gt-column-labels-border-lr-color, var(--_gt-border)); }
 #speedup-broadcast .gt_col_heading { color: var(--_gt-font-color-column-labels); background-color: var(--gt-column-labels-background-color, var(--_gt-background)); font-size: var(--gt-column-labels-font-size, 100%); font-weight: var(--gt-column-labels-font-weight, normal); text-transform: var(--gt-column-labels-text-transform, inherit); border-left-style: var(--gt-column-labels-vlines-style, none); border-left-width: var(--gt-column-labels-vlines-width, 1px); border-left-color: var(--gt-column-labels-vlines-color, var(--_gt-border)); border-right-style: var(--gt-column-labels-vlines-style, none); border-right-width: var(--gt-column-labels-vlines-width, 1px); border-right-color: var(--gt-column-labels-vlines-color, var(--_gt-border)); vertical-align: bottom; padding-top: var(--gt-column-labels-padding, 5px); padding-bottom: calc(var(--gt-column-labels-padding, 5px) + 1px); padding-left: var(--gt-column-labels-padding-horizontal, 5px); padding-right: var(--gt-column-labels-padding-horizontal, 5px); overflow-x: hidden; }
 #speedup-broadcast .gt_column_spanner_outer { color: var(--_gt-font-color-column-labels); background-color: var(--gt-column-labels-background-color, var(--_gt-background)); font-size: var(--gt-column-labels-font-size, 100%); font-weight: var(--gt-column-labels-font-weight, normal); text-transform: var(--gt-column-labels-text-transform, inherit); padding-top: 0; padding-bottom: 0; padding-left: 4px; padding-right: 4px; }
 #speedup-broadcast .gt_column_spanner_outer:first-child { padding-left: 0; }
 #speedup-broadcast .gt_column_spanner_outer:last-child { padding-right: 0; }
 #speedup-broadcast .gt_column_spanner { border-bottom-style: var(--gt-column-labels-border-bottom-style, solid); border-bottom-width: var(--gt-column-labels-border-bottom-width, 2px); border-bottom-color: var(--gt-column-labels-border-bottom-color, var(--_gt-border)); vertical-align: bottom; padding-top: var(--gt-column-labels-padding, 5px); padding-bottom: var(--gt-column-labels-padding, 5px); overflow-x: hidden; display: inline-block; width: 100%; }
 #speedup-broadcast .gt_spanner_row { border-bottom-style: hidden; }
 #speedup-broadcast .gt_group_heading { padding-top: var(--gt-row-group-padding, 8px); padding-bottom: var(--gt-row-group-padding, 8px); padding-left: var(--gt-row-group-padding-horizontal, 5px); padding-right: var(--gt-row-group-padding-horizontal, 5px); color: var(--_gt-font-color-row-group); background-color: var(--gt-row-group-background-color, var(--_gt-background)); font-size: var(--gt-row-group-font-size, 100%); font-weight: var(--gt-row-group-font-weight, initial); text-transform: var(--gt-row-group-text-transform, inherit); border-top-style: var(--gt-row-group-border-top-style, solid); border-top-width: var(--gt-row-group-border-top-width, 2px); border-top-color: var(--gt-row-group-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-row-group-border-bottom-style, solid); border-bottom-width: var(--gt-row-group-border-bottom-width, 2px); border-bottom-color: var(--gt-row-group-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-row-group-border-left-style, none); border-left-width: var(--gt-row-group-border-left-width, 1px); border-left-color: var(--gt-row-group-border-left-color, var(--_gt-border)); border-right-style: var(--gt-row-group-border-right-style, none); border-right-width: var(--gt-row-group-border-right-width, 1px); border-right-color: var(--gt-row-group-border-right-color, var(--_gt-border)); vertical-align: middle; text-align: left; }
 #speedup-broadcast .gt_empty_group_heading { padding: 0.5px; color: var(--_gt-font-color-row-group); background-color: var(--gt-row-group-background-color, var(--_gt-background)); font-size: var(--gt-row-group-font-size, 100%); font-weight: var(--gt-row-group-font-weight, initial); border-top-style: var(--gt-row-group-border-top-style, solid); border-top-width: var(--gt-row-group-border-top-width, 2px); border-top-color: var(--gt-row-group-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-row-group-border-bottom-style, solid); border-bottom-width: var(--gt-row-group-border-bottom-width, 2px); border-bottom-color: var(--gt-row-group-border-bottom-color, var(--_gt-border)); vertical-align: middle; }
 #speedup-broadcast .gt_from_md> :first-child { margin-top: 0; }
 #speedup-broadcast .gt_from_md> :last-child { margin-bottom: 0; }
 #speedup-broadcast .gt_row { padding-top: var(--gt-data-row-padding, 8px); padding-bottom: var(--gt-data-row-padding, 8px); padding-left: var(--gt-data-row-padding-horizontal, 5px); padding-right: var(--gt-data-row-padding-horizontal, 5px); margin: 10px; border-top-style: var(--gt-table-body-hlines-style, solid); border-top-width: var(--gt-table-body-hlines-width, 1px); border-top-color: var(--gt-table-body-hlines-color, var(--_gt-border)); border-left-style: var(--gt-table-body-vlines-style, none); border-left-width: var(--gt-table-body-vlines-width, 1px); border-left-color: var(--gt-table-body-vlines-color, var(--_gt-border)); border-right-style: var(--gt-table-body-vlines-style, none); border-right-width: var(--gt-table-body-vlines-width, 1px); border-right-color: var(--gt-table-body-vlines-color, var(--_gt-border)); vertical-align: middle; overflow-x: hidden; }
 #speedup-broadcast .gt_stub { color: var(--_gt-font-color-stub); background-color: var(--gt-stub-background-color, var(--_gt-background)); font-size: var(--gt-stub-font-size, 100%); font-weight: var(--gt-stub-font-weight, initial); text-transform: var(--gt-stub-text-transform, inherit); border-right-style: var(--gt-stub-border-style, solid); border-right-width: var(--gt-stub-border-width, 2px); border-right-color: var(--gt-stub-border-color, var(--_gt-border)); padding-left: var(--gt-data-row-padding-horizontal, 5px); padding-right: var(--gt-data-row-padding-horizontal, 5px); }
 #speedup-broadcast .gt_indent_1 { text-indent: var(--gt-stub-indent-length, 5px); }
 #speedup-broadcast .gt_indent_2 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 2); }
 #speedup-broadcast .gt_indent_3 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 3); }
 #speedup-broadcast .gt_indent_4 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 4); }
 #speedup-broadcast .gt_indent_5 { text-indent: calc(var(--gt-stub-indent-length, 5px) * 5); }
 #speedup-broadcast .gt_stub_row_group { color: var(--_gt-font-color-stub-row-group); background-color: var(--gt-stub-row-group-background-color, var(--_gt-background)); font-size: var(--gt-stub-row-group-font-size, 100%); font-weight: var(--gt-stub-row-group-font-weight, initial); text-transform: var(--gt-stub-row-group-text-transform, inherit); border-right-style: var(--gt-stub-row-group-border-style, solid); border-right-width: var(--gt-stub-row-group-border-width, 2px); border-right-color: var(--gt-stub-row-group-border-color, var(--_gt-border)); padding-left: var(--gt-row-group-padding-horizontal, 5px); padding-right: var(--gt-row-group-padding-horizontal, 5px); vertical-align: top; }
 #speedup-broadcast .gt_row_group_first td { border-top-width: var(--gt-row-group-border-top-width, 2px); }
 #speedup-broadcast .gt_row_group_first th { border-top-width: var(--gt-row-group-border-top-width, 2px); }
 #speedup-broadcast .gt_striped { color: var(--_gt-font-color-row-striping); background-color: var(--gt-row-striping-background-color, var(--_gt-stripe)); }
 #speedup-broadcast .gt_table_body { border-top-style: var(--gt-table-body-border-top-style, solid); border-top-width: var(--gt-table-body-border-top-width, 2px); border-top-color: var(--gt-table-body-border-top-color, var(--_gt-border)); border-bottom-style: var(--gt-table-body-border-bottom-style, solid); border-bottom-width: var(--gt-table-body-border-bottom-width, 2px); border-bottom-color: var(--gt-table-body-border-bottom-color, var(--_gt-border)); }
 #speedup-broadcast .gt_summary_row { color: var(--_gt-font-color-summary-row); background-color: var(--gt-summary-row-background-color, var(--_gt-background)); text-transform: var(--gt-summary-row-text-transform, inherit); padding-top: var(--gt-summary-row-padding, 8px); padding-bottom: var(--gt-summary-row-padding, 8px); padding-left: var(--gt-summary-row-padding-horizontal, 5px); padding-right: var(--gt-summary-row-padding-horizontal, 5px); }
 #speedup-broadcast .gt_first_summary_row { border-top-style: var(--gt-summary-row-border-style, solid); border-top-width: var(--gt-summary-row-border-width, 2px); border-top-color: var(--gt-summary-row-border-color, var(--_gt-border)); }
 #speedup-broadcast .gt_last_summary_row_top { border-bottom-style: var(--gt-summary-row-border-style, solid); border-bottom-width: var(--gt-summary-row-border-width, 2px); border-bottom-color: var(--gt-summary-row-border-color, var(--_gt-border)); }
 #speedup-broadcast .gt_grand_summary_row { color: var(--_gt-font-color-grand-summary-row); background-color: var(--gt-grand-summary-row-background-color, var(--_gt-background)); text-transform: var(--gt-grand-summary-row-text-transform, inherit); padding-top: var(--gt-grand-summary-row-padding, 8px); padding-bottom: var(--gt-grand-summary-row-padding, 8px); padding-left: var(--gt-grand-summary-row-padding-horizontal, 5px); padding-right: var(--gt-grand-summary-row-padding-horizontal, 5px); }
 #speedup-broadcast .gt_first_grand_summary_row_bottom { border-top-style: var(--gt-grand-summary-row-border-style, double); border-top-width: var(--gt-grand-summary-row-border-width, 6px); border-top-color: var(--gt-grand-summary-row-border-color, var(--_gt-border)); }
 #speedup-broadcast .gt_last_grand_summary_row_top { border-bottom-style: var(--gt-grand-summary-row-border-style, double); border-bottom-width: var(--gt-grand-summary-row-border-width, 6px); border-bottom-color: var(--gt-grand-summary-row-border-color, var(--_gt-border)); }
 #speedup-broadcast .gt_sourcenotes { color: var(--_gt-font-color-source-notes); background-color: var(--gt-source-notes-background-color, var(--_gt-background)); border-bottom-style: var(--gt-source-notes-border-bottom-style, none); border-bottom-width: var(--gt-source-notes-border-bottom-width, 2px); border-bottom-color: var(--gt-source-notes-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-source-notes-border-lr-style, none); border-left-width: var(--gt-source-notes-border-lr-width, 2px); border-left-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-source-notes-border-lr-style, none); border-right-width: var(--gt-source-notes-border-lr-width, 2px); border-right-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); }
 #speedup-broadcast .gt_sourcenote { font-size: var(--gt-source-notes-font-size, 90%); padding-top: var(--gt-source-notes-padding, 4px); padding-bottom: var(--gt-source-notes-padding, 4px); padding-left: var(--gt-source-notes-padding-horizontal, 5px); padding-right: var(--gt-source-notes-padding-horizontal, 5px); text-align: left; }
 #speedup-broadcast .gt_left { text-align: left; }
 #speedup-broadcast .gt_center { text-align: center; }
 #speedup-broadcast .gt_right { text-align: right; font-variant-numeric: tabular-nums; }
 #speedup-broadcast .gt_font_normal { font-weight: normal; }
 #speedup-broadcast .gt_font_bold { font-weight: bold; }
 #speedup-broadcast .gt_font_italic { font-style: italic; }
 #speedup-broadcast .gt_super { font-size: 65%; }
 #speedup-broadcast .gt_footnotes { color: var(--_gt-font-color-footnotes); background-color: var(--gt-footnotes-background-color, var(--_gt-background)); border-bottom-style: none; border-bottom-width: 2px; border-bottom-color: #D3D3D3; border-left-style: none; border-left-width: 2px; border-left-color: #D3D3D3; border-right-style: none; border-right-width: 2px; border-right-color: #D3D3D3; }
 #speedup-broadcast .gt_footnote { margin: 0px; font-size: 90%; padding-top: 4px; padding-bottom: 4px; padding-left: 5px; padding-right: 5px; }
 #speedup-broadcast .gt_sourcenotes { color: var(--_gt-font-color-source-notes); background-color: var(--gt-source-notes-background-color, var(--_gt-background)); border-bottom-style: var(--gt-source-notes-border-bottom-style, none); border-bottom-width: var(--gt-source-notes-border-bottom-width, 2px); border-bottom-color: var(--gt-source-notes-border-bottom-color, var(--_gt-border)); border-left-style: var(--gt-source-notes-border-lr-style, none); border-left-width: var(--gt-source-notes-border-lr-width, 2px); border-left-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); border-right-style: var(--gt-source-notes-border-lr-style, none); border-right-width: var(--gt-source-notes-border-lr-width, 2px); border-right-color: var(--gt-source-notes-border-lr-color, var(--_gt-border)); }
 #speedup-broadcast .gt_sourcenote { font-size: var(--gt-source-notes-font-size, 90%); padding-top: var(--gt-source-notes-padding, 4px); padding-bottom: var(--gt-source-notes-padding, 4px); padding-left: var(--gt-source-notes-padding-horizontal, 5px); padding-right: var(--gt-source-notes-padding-horizontal, 5px); text-align: left; }
 #speedup-broadcast .gt_footnote_marks { font-size: 75%; vertical-align: 0.4em; position: initial; }
 #speedup-broadcast .gt_asterisk { font-size: 100%; vertical-align: 0; }
 #speedup-broadcast .gt_table a { color: inherit; font-weight: inherit; text-decoration: underline; text-underline-position: under; text-underline-offset: auto; }
</style>
<table class="gt_table" aria-labelledby="speedup-broadcast-title" aria-describedby="speedup-broadcast-subtitle" data-quarto-disable-processing="false" data-quarto-bootstrap="false">
<thead>
  <tr class="gt_heading">
    <td colspan="18" class="gt_heading gt_title gt_font_normal" id="speedup-broadcast-title"><strong>broadcast</strong> regime</td>
  </tr>
  <tr class="gt_heading">
    <td colspan="18" class="gt_heading gt_subtitle gt_font_normal gt_bottom_border" id="speedup-broadcast-subtitle">speedup vs scipy at each row count</td>
  </tr>
<tr class="gt_col_headings gt_spanner_row">
  <th class="gt_col_heading gt_columns_bottom_border gt_left" rowspan="2" colspan="2" scope="colgroup"></th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="6" scope="colgroup" id="speedup-broadcast-density-and-probabilities">
    <span class="gt_column_spanner">density and probabilities</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="2" scope="colgroup" id="speedup-broadcast-quantiles">
    <span class="gt_column_spanner">quantiles</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="4" scope="colgroup" id="speedup-broadcast-sampling">
    <span class="gt_column_spanner">sampling</span>
  </th>
  <th class="gt_center gt_columns_top_border gt_column_spanner_outer" rowspan="1" colspan="4" scope="colgroup" id="speedup-broadcast-moments">
    <span class="gt_column_spanner">moments</span>
  </th>
</tr>
<tr class="gt_col_headings">
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-pdf-pmf">pdf/pmf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-log_pdf-log_pmf">log_pdf/log_pmf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-cdf">cdf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-log_cdf">log_cdf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-sf">sf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-log_sf">log_sf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-ppf">ppf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-isf">isf</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-sample">sample</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-samples-5">samples ×5</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-samples-10">samples ×10</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-samples-20">samples ×20</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-mean">mean</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-variance">variance</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-std">std</th>
  <th class="gt_col_heading gt_columns_bottom_border gt_center" rowspan="1" colspan="1" scope="col" id="speedup-broadcast-entropy">entropy</th>
</tr>
</thead>
<tbody class="gt_table_body">
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-bernoulli">bernoulli</th>
    <th scope="row" id="speedup-broadcast-stub-1" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #fff5eb;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.54×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.078×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.078×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-1 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.08×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-2" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #bbd8fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #cee2fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">8.2×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #b0d3fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">26×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.085×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.075×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.078×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-2 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.082×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-3" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #98c7fd;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">63×</td>
    <td style="color: #000000; background-color: #add1fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">30×</td>
    <td style="color: #000000; background-color: #acd1fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">31×</td>
    <td style="color: #000000; background-color: #b2d4fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">24×</td>
    <td style="color: #000000; background-color: #b0d3fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">26×</td>
    <td style="color: #000000; background-color: #8fbefb;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">96×</td>
    <td style="color: #000000; background-color: #8fbffb;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">94×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #bddafe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #ffd7b0;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.086×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.076×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-bernoulli speedup-broadcast-stub-3 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.085×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-beta">beta</th>
    <th scope="row" id="speedup-broadcast-stub-4" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #ffeedd;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.35×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-broadcast-beta speedup-broadcast-stub-4 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.66×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-5" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c3ddfe;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #9ecafd;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">52×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #9fcafd;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">50×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">7.4×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #ffdfbe;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffddbb;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #fff9f4;" headers="speedup-broadcast-beta speedup-broadcast-stub-5 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.71×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-6" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #9ac8fd;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">59×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #9bc9fd;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">58×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">7.3×</td>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #ffdebd;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffdebc;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-broadcast-beta speedup-broadcast-stub-6 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.73×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-binomial">binomial</th>
    <th scope="row" id="speedup-broadcast-stub-7" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffe7cf;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.23×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.93×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.089×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.083×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.089×</td>
    <td style="color: #000000; background-color: #ffe2c4;" headers="speedup-broadcast-binomial speedup-broadcast-stub-7 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.17×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-8" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d0e3fe;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">7.6×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">8.9×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">7.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.086×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.085×</td>
    <td style="color: #000000; background-color: #ffe3c6;" headers="speedup-broadcast-binomial speedup-broadcast-stub-8 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.17×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-9" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #ecf3ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">7.8×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.088×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.085×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.09×</td>
    <td style="color: #000000; background-color: #ffe3c7;" headers="speedup-broadcast-binomial speedup-broadcast-stub-9 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.18×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-cauchy">cauchy</th>
    <th scope="row" id="speedup-broadcast-stub-10" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff3e7;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.48×</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #fffdfa;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">0.87×</td>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #f9fcff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.24×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.77×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffce9d;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-10 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.048×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-11" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d9e8ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffce9d;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-11 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.048×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-12" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">9×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffcf9e;" headers="speedup-broadcast-cauchy speedup-broadcast-stub-12 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.049×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-chi">chi</th>
    <th scope="row" id="speedup-broadcast-stub-13" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #ffe9d3;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.26×</td>
    <td style="color: #000000; background-color: #fff9f2;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.67×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #ffe0c1;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.15×</td>
    <td style="color: #000000; background-color: #ffe2c4;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.16×</td>
    <td style="color: #000000; background-color: #ffe1c3;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.16×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-broadcast-chi speedup-broadcast-stub-13 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.21×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-14" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #b9d7fe;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #b9d8fe;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #ffe1c3;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.16×</td>
    <td style="color: #000000; background-color: #ffe1c3;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.16×</td>
    <td style="color: #000000; background-color: #ffe1c2;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.15×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-chi speedup-broadcast-stub-14 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-15" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #ffe0c1;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.15×</td>
    <td style="color: #000000; background-color: #ffe0c1;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.15×</td>
    <td style="color: #000000; background-color: #ffe1c3;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.16×</td>
    <td style="color: #000000; background-color: #ffe7ce;" headers="speedup-broadcast-chi speedup-broadcast-stub-15 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.22×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-chisquared">chisquared</th>
    <th scope="row" id="speedup-broadcast-stub-16" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f4f8ff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">9.7×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">9.6×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #ffe7d0;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.23×</td>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.65×</td>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.082×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.078×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-16 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-17" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #f6f9ff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.078×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-17 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.21×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-18" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #bbd8fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #bbd9fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.088×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.082×</td>
    <td style="color: #000000; background-color: #ffd6ad;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.08×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-chisquared speedup-broadcast-stub-18 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-discrete_uniform">discrete_uniform</th>
    <th scope="row" id="speedup-broadcast-stub-19" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff9f4;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.71×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">0.87×</td>
    <td style="color: #000000; background-color: #fffdfa;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">0.87×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">0.88×</td>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">0.81×</td>
    <td style="color: #000000; background-color: #fffcf9;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">0.82×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #ffe2c5;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.17×</td>
    <td style="color: #000000; background-color: #ffecd8;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">0.3×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">0.58×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.093×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-19 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.099×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-20" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #ffefdf;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.38×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-20 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.1×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-21" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #bbd8fe;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #b3d4fe;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">7.2×</td>
    <td style="color: #000000; background-color: #bad8fe;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">18×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.99×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.096×</td>
    <td style="color: #000000; background-color: #ffdbb7;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-discrete_uniform speedup-broadcast-stub-21 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.1×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-exponential">exponential</th>
    <th scope="row" id="speedup-broadcast-stub-22" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff7ef;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.61×</td>
    <td style="color: #000000; background-color: #fff8f0;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">0.63×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">0.87×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">0.66×</td>
    <td style="color: #000000; background-color: #fff4ea;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">0.52×</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">0.92×</td>
    <td style="color: #000000; background-color: #fffbf8;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">0.8×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffebd7;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.3×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">0.57×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.065×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.061×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.066×</td>
    <td style="color: #000000; background-color: #ffcf9f;" headers="speedup-broadcast-exponential speedup-broadcast-stub-22 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.051×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-23" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.77×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #ffd4a8;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.067×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.065×</td>
    <td style="color: #000000; background-color: #ffd4a8;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.067×</td>
    <td style="color: #000000; background-color: #ffd0a0;" headers="speedup-broadcast-exponential speedup-broadcast-stub-23 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.052×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-24" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c8e0fe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #edf4ff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">2.2×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.061×</td>
    <td style="color: #000000; background-color: #ffd4a9;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.069×</td>
    <td style="color: #000000; background-color: #ffd0a0;" headers="speedup-broadcast-exponential speedup-broadcast-stub-24 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.052×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-gamma">gamma</th>
    <th scope="row" id="speedup-broadcast-stub-25" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #bfdbfe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #fff6ec;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.57×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #ffd4a8;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.068×</td>
    <td style="color: #000000; background-color: #ffd5aa;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.072×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.073×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-gamma speedup-broadcast-stub-25 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-26" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #a8cffe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">36×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #a8cffe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">36×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #ffd6ac;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.077×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.073×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-gamma speedup-broadcast-stub-26 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-27" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #a5cdfd;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">41×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #a5cdfd;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">41×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.8×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd5aa;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.072×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.075×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-broadcast-gamma speedup-broadcast-stub-27 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.21×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-geometric">geometric</th>
    <th scope="row" id="speedup-broadcast-stub-28" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffffe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.97×</td>
    <td style="color: #000000; background-color: #fffffe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">0.98×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fffaf6;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">0.75×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #ffe2c6;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.17×</td>
    <td style="color: #000000; background-color: #fff1e3;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.43×</td>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">0.79×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdbb7;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd5aa;" headers="speedup-broadcast-geometric speedup-broadcast-stub-28 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.071×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-29" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">9×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.91×</td>
    <td style="color: #000000; background-color: #ecf3ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffdbb7;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-broadcast-geometric speedup-broadcast-stub-29 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.074×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-30" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c2dcfe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #b2d4fe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">25×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #b3d4fe;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">24×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #ffddba;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.12×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdcb8;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffd5ab;" headers="speedup-broadcast-geometric speedup-broadcast-stub-30 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.074×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-gumbel">gumbel</th>
    <th scope="row" id="speedup-broadcast-stub-31" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffbf7;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.78×</td>
    <td style="color: #000000; background-color: #fffcfa;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">0.82×</td>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">0.82×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">0.92×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #ffe3c7;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.18×</td>
    <td style="color: #000000; background-color: #fff7ef;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.61×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f1f6ff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.064×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.063×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.065×</td>
    <td style="color: #000000; background-color: #ffcd9b;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-31 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.045×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-32" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #f9fcff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.065×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.063×</td>
    <td style="color: #000000; background-color: #ffd4a8;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.067×</td>
    <td style="color: #000000; background-color: #ffcd9b;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-32 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.045×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-33" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.065×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.062×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.065×</td>
    <td style="color: #000000; background-color: #ffce9d;" headers="speedup-broadcast-gumbel speedup-broadcast-stub-33 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.047×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-inversegamma">inversegamma</th>
    <th scope="row" id="speedup-broadcast-stub-34" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #c1dcfe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #a3cdfd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">43×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.22×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.22×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-34 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-35" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #a9cffe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">34×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #acd1fe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">31×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #b1d3fe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">26×</td>
    <td style="color: #000000; background-color: #95c6fd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">72×</td>
    <td style="color: #000000; background-color: #8bb9fa;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">118×</td>
    <td style="color: #000000; background-color: #85aef7;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">167×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-35 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.21×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-36" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">9.9×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #a6cefd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">39×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #a9cffe;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">34×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #9ac8fd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">60×</td>
    <td style="color: #000000; background-color: #8ab6f9;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">128×</td>
    <td style="color: #000000; background-color: #85aff7;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">163×</td>
    <td style="color: #000000; background-color: #82aaf5;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">196×</td>
    <td style="color: #000000; background-color: #ffe6ce;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.22×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #ffe6cd;" headers="speedup-broadcast-inversegamma speedup-broadcast-stub-36 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.22×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-laplace">laplace</th>
    <th scope="row" id="speedup-broadcast-stub-37" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.65×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #eff5ff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">2×</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffdebd;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.13×</td>
    <td style="color: #000000; background-color: #fff8f0;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.63×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.06×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.057×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.063×</td>
    <td style="color: #000000; background-color: #ffcf9f;" headers="speedup-broadcast-laplace speedup-broadcast-stub-37 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.051×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-38" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #f6f9ff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.061×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.058×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.062×</td>
    <td style="color: #000000; background-color: #ffcf9f;" headers="speedup-broadcast-laplace speedup-broadcast-stub-38 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.051×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-39" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #bdd9fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #b4d5fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">23×</td>
    <td style="color: #000000; background-color: #bfdafe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">9.7×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.059×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.057×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.061×</td>
    <td style="color: #000000; background-color: #ffcf9f;" headers="speedup-broadcast-laplace speedup-broadcast-stub-39 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.051×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-lognormal">lognormal</th>
    <th scope="row" id="speedup-broadcast-stub-40" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f9fcff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #f8fbff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fafcff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #ffe1c2;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.15×</td>
    <td style="color: #000000; background-color: #fff4e8;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.5×</td>
    <td style="color: #000000; background-color: #fffefe;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">0.96×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-40 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.059×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-41" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #fcfdff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd1a2;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.056×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-41 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.061×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-42" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #c8dffe;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">5×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.3×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd0a1;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.054×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-lognormal speedup-broadcast-stub-42 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.064×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-negativebinomial">negativebinomial</th>
    <th scope="row" id="speedup-broadcast-stub-43" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #cee3fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #bddafe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #fffbf6;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.76×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #e0ecff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.086×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.091×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.09×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-43 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-44" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">4.7×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">7.9×</td>
    <td style="color: #000000; background-color: #c1dbfe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #b7d6fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #b8d7fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">20×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">3.9×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">6.9×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.086×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.088×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.088×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-44 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-45" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">8.6×</td>
    <td style="color: #000000; background-color: #b5d5fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">22×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #cae1fe;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">9.4×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.087×</td>
    <td style="color: #000000; background-color: #ffd8b0;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.087×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-negativebinomial speedup-broadcast-stub-45 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-normal">normal</th>
    <th scope="row" id="speedup-broadcast-stub-46" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.66×</td>
    <td style="color: #000000; background-color: #fff9f3;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">0.7×</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">0.91×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #fefeff;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffe9d3;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.26×</td>
    <td style="color: #000000; background-color: #fff3e8;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">0.49×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.059×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.057×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.061×</td>
    <td style="color: #000000; background-color: #ffce9c;" headers="speedup-broadcast-normal speedup-broadcast-stub-46 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.047×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-47" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #deecff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.65×</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.061×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.06×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-normal speedup-broadcast-stub-47 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-48" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #c0dbfe;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">14×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">6.3×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.8×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.06×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.059×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.063×</td>
    <td style="color: #000000; background-color: #ffce9d;" headers="speedup-broadcast-normal speedup-broadcast-stub-48 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.048×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-pareto">pareto</th>
    <th scope="row" id="speedup-broadcast-stub-49" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fffcf8;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.82×</td>
    <td style="color: #000000; background-color: #fbfcff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #fffcf9;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">0.83×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #fffcfa;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">0.85×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">0.94×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">0.94×</td>
    <td style="color: #000000; background-color: #ffe4c9;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.19×</td>
    <td style="color: #000000; background-color: #fff6ec;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.56×</td>
    <td style="color: #000000; background-color: #feffff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1×</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #ffdab4;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.099×</td>
    <td style="color: #000000; background-color: #ffdbb7;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffd1a2;" headers="speedup-broadcast-pareto speedup-broadcast-stub-49 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.056×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-50" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">2.9×</td>
    <td style="color: #000000; background-color: #bedafe;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">15×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.095×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-broadcast-pareto speedup-broadcast-stub-50 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.058×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-51" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #cce2fe;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">8.7×</td>
    <td style="color: #000000; background-color: #e0edff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">3.8×</td>
    <td style="color: #000000; background-color: #c3dcfe;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">13×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #abd0fe;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">32×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #d5e7ff;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">6×</td>
    <td style="color: #000000; background-color: #d4e6fe;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.4×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.096×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-broadcast-pareto speedup-broadcast-stub-51 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.058×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-poisson">poisson</th>
    <th scope="row" id="speedup-broadcast-stub-52" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #fff8f1;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.66×</td>
    <td style="color: #000000; background-color: #f0f6ff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">1.9×</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.6×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #fff5ec;" headers="speedup-broadcast-poisson speedup-broadcast-stub-52 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.55×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-53" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #a4cdfd;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">42×</td>
    <td style="color: #000000; background-color: #a4cdfd;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">42×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #d0e4fe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">7.5×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">9.9×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-poisson speedup-broadcast-stub-53 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-54" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #add1fe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">30×</td>
    <td style="color: #000000; background-color: #a6cefd;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">40×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">4.1×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #deebff;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">4.2×</td>
    <td style="color: #000000; background-color: #a2ccfd;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">45×</td>
    <td style="color: #000000; background-color: #a2ccfd;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">44×</td>
    <td style="color: #000000; background-color: #d5e6fe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">6.2×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #c3ddfe;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #ffe6cc;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.21×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.2×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-broadcast-poisson speedup-broadcast-stub-54 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.57×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-studentst">studentst</th>
    <th scope="row" id="speedup-broadcast-stub-55" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #e7f1ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">2.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">5.3×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #ffe7ce;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.22×</td>
    <td style="color: #000000; background-color: #fff9f4;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.71×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ecf4ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">2.3×</td>
    <td style="color: #000000; background-color: #ffeedc;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.34×</td>
    <td style="color: #000000; background-color: #ffeedc;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.35×</td>
    <td style="color: #000000; background-color: #ffeedc;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.35×</td>
    <td style="color: #000000; background-color: #ffe5cb;" headers="speedup-broadcast-studentst speedup-broadcast-stub-55 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-56" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">10×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">9×</td>
    <td style="color: #000000; background-color: #c6defe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">9.1×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #e6f0ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3×</td>
    <td style="color: #000000; background-color: #f9fbff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.3×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #ffeedd;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.36×</td>
    <td style="color: #000000; background-color: #ffeedc;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.35×</td>
    <td style="color: #000000; background-color: #ffeedd;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.36×</td>
    <td style="color: #000000; background-color: #ffe5ca;" headers="speedup-broadcast-studentst speedup-broadcast-stub-56 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.2×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-57" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #b6d6fe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">21×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">9.6×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #c5defe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #ebf3ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #d9e8ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #d3e6fe;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.5×</td>
    <td style="color: #000000; background-color: #ffefde;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.37×</td>
    <td style="color: #000000; background-color: #ffeedc;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.34×</td>
    <td style="color: #000000; background-color: #ffeddc;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.34×</td>
    <td style="color: #000000; background-color: #ffe4c9;" headers="speedup-broadcast-studentst speedup-broadcast-stub-57 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.19×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-triangular">triangular</th>
    <th scope="row" id="speedup-broadcast-stub-58" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #f1f7ff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #fffaf4;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">0.72×</td>
    <td style="color: #000000; background-color: #fffaf5;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">0.75×</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #fff1e2;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.41×</td>
    <td style="color: #000000; background-color: #fffefc;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">0.91×</td>
    <td style="color: #000000; background-color: #f2f7ff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">1.8×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffd8b1;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.089×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-triangular speedup-broadcast-stub-58 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.061×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-59" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">8.3×</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #c7dffe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">11×</td>
    <td style="color: #000000; background-color: #bddafe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.6×</td>
    <td style="color: #000000; background-color: #fffefd;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.93×</td>
    <td style="color: #000000; background-color: #e5efff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #d8e8ff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.4×</td>
    <td style="color: #000000; background-color: #cde2fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">8.4×</td>
    <td style="color: #000000; background-color: #ffdab5;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.094×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-triangular speedup-broadcast-stub-59 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.062×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-60" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #a4cdfd;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">41×</td>
    <td style="color: #000000; background-color: #c4ddfe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">12×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #b0d3fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">27×</td>
    <td style="color: #000000; background-color: #aed2fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">28×</td>
    <td style="color: #000000; background-color: #afd2fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">27×</td>
    <td style="color: #000000; background-color: #cae1fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">9.4×</td>
    <td style="color: #000000; background-color: #c9e0fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">9.9×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">5.2×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">9.6×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ffd9b3;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.097×</td>
    <td style="color: #000000; background-color: #ffd7af;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.084×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-triangular speedup-broadcast-stub-60 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.062×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-uniform">uniform</th>
    <th scope="row" id="speedup-broadcast-stub-61" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fff4e9;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">0.51×</td>
    <td style="color: #000000; background-color: #fffdfa;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">0.87×</td>
    <td style="color: #000000; background-color: #fff3e7;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">0.47×</td>
    <td style="color: #000000; background-color: #f4f9ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">1.6×</td>
    <td style="color: #000000; background-color: #fff4e8;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">0.5×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #fff5ec;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">0.55×</td>
    <td style="color: #000000; background-color: #fff6ed;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">0.58×</td>
    <td style="color: #000000; background-color: #ffd9b2;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.092×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.25×</td>
    <td style="color: #000000; background-color: #fff3e6;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">0.47×</td>
    <td style="color: #000000; background-color: #fffdfb;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">0.89×</td>
    <td style="color: #000000; background-color: #ffd1a2;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.056×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.059×</td>
    <td style="color: #000000; background-color: #ffd3a7;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.065×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-uniform speedup-broadcast-stub-61 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">–</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-62" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #dae9ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">4.9×</td>
    <td style="color: #000000; background-color: #eaf2ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">2.5×</td>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">9.5×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">2.6×</td>
    <td style="color: #000000; background-color: #cbe1fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">9.2×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #e8f1ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #fff7f0;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.62×</td>
    <td style="color: #000000; background-color: #f3f8ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">1.7×</td>
    <td style="color: #000000; background-color: #e3efff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">3.3×</td>
    <td style="color: #000000; background-color: #d6e7ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">5.9×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.059×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.06×</td>
    <td style="color: #000000; background-color: #ffd3a6;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.063×</td>
    <td style="color: #000000; background-color: #ffcf9f;" headers="speedup-broadcast-uniform speedup-broadcast-stub-62 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.051×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-63" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #cae0fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">9.7×</td>
    <td style="color: #000000; background-color: #b9d7fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">19×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">17×</td>
    <td style="color: #000000; background-color: #cae1fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">9.4×</td>
    <td style="color: #000000; background-color: #bcd9fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">16×</td>
    <td style="color: #000000; background-color: #d1e4fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">7.1×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #ddebff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">4.4×</td>
    <td style="color: #000000; background-color: #d7e7ff;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.7×</td>
    <td style="color: #000000; background-color: #cfe3fe;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">7.7×</td>
    <td style="color: #000000; background-color: #ffd2a4;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.06×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.063×</td>
    <td style="color: #000000; background-color: #ffd2a5;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.062×</td>
    <td style="color: #000000; background-color: #ffd0a1;" headers="speedup-broadcast-uniform speedup-broadcast-stub-63 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.054×</td>
  </tr>
  <tr class="gt_row_group_first">
  <th class="gt_row gt_left gt_stub_row_group"
    rowspan="3" scope="rowgroup" id="speedup-broadcast-weibull">weibull</th>
    <th scope="row" id="speedup-broadcast-stub-64" class="gt_row gt_left gt_stub">10k</th>
    <td style="color: #000000; background-color: #fbfdff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">1.2×</td>
    <td style="color: #000000; background-color: #f6faff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #eef5ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">2.1×</td>
    <td style="color: #000000; background-color: #fffdfc;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">0.9×</td>
    <td style="color: #000000; background-color: #fffcf9;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">0.83×</td>
    <td style="color: #000000; background-color: #fdfeff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">1.1×</td>
    <td style="color: #000000; background-color: #ffffff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">0.99×</td>
    <td style="color: #000000; background-color: #ffe8d1;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">0.25×</td>
    <td style="color: #000000; background-color: #fffaf6;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">0.75×</td>
    <td style="color: #000000; background-color: #f7faff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">1.4×</td>
    <td style="color: #000000; background-color: #eaf3ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">2.4×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.083×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdcb8;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffd0a1;" headers="speedup-broadcast-weibull speedup-broadcast-stub-64 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.054×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-65" class="gt_row gt_left gt_stub">100k</th>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #dceaff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #d2e4fe;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">7×</td>
    <td style="color: #000000; background-color: #e9f2ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">2.7×</td>
    <td style="color: #000000; background-color: #f3f4f6;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">–</td>
    <td style="color: #000000; background-color: #e3eeff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">3.4×</td>
    <td style="color: #000000; background-color: #e4efff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">3.2×</td>
    <td style="color: #000000; background-color: #f5f9ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">1.5×</td>
    <td style="color: #000000; background-color: #e1edff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">3.7×</td>
    <td style="color: #000000; background-color: #d9e9ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">5.1×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.083×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffdbb7;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffd0a1;" headers="speedup-broadcast-weibull speedup-broadcast-stub-65 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.055×</td>
  </tr>
  <tr>
    <th scope="row" id="speedup-broadcast-stub-66" class="gt_row gt_left gt_stub">1M</th>
    <td style="color: #000000; background-color: #dcebff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-density-and-probabilities speedup-broadcast-pdf-pmf" class="gt_row gt_center">4.5×</td>
    <td style="color: #000000; background-color: #d2e5fe;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-density-and-probabilities speedup-broadcast-log_pdf-log_pmf" class="gt_row gt_center">6.7×</td>
    <td style="color: #000000; background-color: #dfecff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-density-and-probabilities speedup-broadcast-cdf" class="gt_row gt_center">4×</td>
    <td style="color: #000000; background-color: #cce1fe;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-density-and-probabilities speedup-broadcast-log_cdf" class="gt_row gt_center">8.8×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-density-and-probabilities speedup-broadcast-sf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #e2eeff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-density-and-probabilities speedup-broadcast-log_sf" class="gt_row gt_center">3.5×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-quantiles speedup-broadcast-ppf" class="gt_row gt_center">4.8×</td>
    <td style="color: #000000; background-color: #dbeaff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-quantiles speedup-broadcast-isf" class="gt_row gt_center">4.6×</td>
    <td style="color: #000000; background-color: #e5f0ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-sampling speedup-broadcast-sample" class="gt_row gt_center">3.1×</td>
    <td style="color: #000000; background-color: #d7e8ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-sampling speedup-broadcast-samples-5" class="gt_row gt_center">5.5×</td>
    <td style="color: #000000; background-color: #d5e6ff;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-sampling speedup-broadcast-samples-10" class="gt_row gt_center">6.1×</td>
    <td style="color: #000000; background-color: #d3e5fe;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-sampling speedup-broadcast-samples-20" class="gt_row gt_center">6.6×</td>
    <td style="color: #000000; background-color: #ffd7ae;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-moments speedup-broadcast-mean" class="gt_row gt_center">0.082×</td>
    <td style="color: #000000; background-color: #ffdbb6;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-moments speedup-broadcast-variance" class="gt_row gt_center">0.1×</td>
    <td style="color: #000000; background-color: #ffdcb9;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-moments speedup-broadcast-std" class="gt_row gt_center">0.11×</td>
    <td style="color: #000000; background-color: #ffd1a3;" headers="speedup-broadcast-weibull speedup-broadcast-stub-66 speedup-broadcast-moments speedup-broadcast-entropy" class="gt_row gt_center">0.057×</td>
  </tr>
</tbody>
<tfoot><tr class="gt_sourcenotes"><td class="gt_sourcenote" colspan="18"><span class="gt_from_md">– marks a cell that was not measured (a moment the distribution does not define) or that was left out after a failed check.</span></td></tr></tfoot>
</table>
</div>

</details>

<!-- benchmark-summary:end -->
