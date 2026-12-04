#!/bin/sh
# Regenerates the API docs in docs/ from the docstrings in src/mu.
# Run it from anywhere in the repo:  sh docs/build.sh
#
# docs/README.md is the overview (the mu package docstring), and each module
# gets its own page, e.g. docs/mu.api.md. To document another module, add it
# to MODULES below.

set -e
cd "$(dirname "$0")/.."

MODULES="mu.api mu.models mu.itunesimport mu.database mu.file"

# render <module> <output file> <show table of contents: true/false>
render() {
  pydoc-markdown "{
    loaders: [{type: python, search_path: [src], modules: [$1]}],
    processors: [{type: filter}, {type: smart}, {type: crossref}],
    renderer: {
      type: markdown,
      filename: docs/$2,
      render_toc: $3,
      render_toc_title: Contents,
      descriptive_class_title: false
    }
  }"
}

render mu README.md false
for module in $MODULES; do
  render "$module" "$module.md" true
done

echo "Docs written to docs/"
