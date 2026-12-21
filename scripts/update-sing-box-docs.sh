#!/usr/bin/env bash
set -euo pipefail

readonly DOCS_REPOSITORY_URL="${SING_BOX_DOCS_REPOSITORY_URL:-https://github.com/SagerNet/sing-box.sagernet.org.git}"
readonly DOCS_REVISION="${SING_BOX_DOCS_REVISION:-main}"
readonly CORE_REPOSITORY_URL="${SING_BOX_REPOSITORY_URL:-https://github.com/SagerNet/sing-box.git}"
readonly CORE_REVISION="${SING_BOX_REVISION:-testing}"
readonly ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly DESTINATION="${ROOT_DIR}/docs/sing-box"

temporary_directory="$(mktemp -d)"
trap 'rm -rf "${temporary_directory}"' EXIT

echo "Fetching sing-box documentation (${DOCS_REPOSITORY_URL} @ ${DOCS_REVISION})..."
git clone --depth 1 --branch "${DOCS_REVISION}" \
  "${DOCS_REPOSITORY_URL}" "${temporary_directory}/docs"

docs_commit="$(git -C "${temporary_directory}/docs" rev-parse HEAD)"

staging_directory="${temporary_directory}/upstream"
mkdir -p "${staging_directory}"

shopt -s dotglob nullglob
for entry in "${temporary_directory}/docs"/*; do
  name="$(basename "${entry}")"
  case "${name}" in
    .git|.github|.gitmodules|LICENSE|README.md|sing-box)
      continue
      ;;
  esac
  cp -a "${entry}" "${staging_directory}/"
done
shopt -u dotglob nullglob

core_commit=""
if [[ ! -f "${staging_directory}/schema.json" ]]; then
  pinned_core_commit="$(git -C "${temporary_directory}/docs" ls-tree HEAD sing-box | awk '$2 == "commit" { print $3 }')"
  core_target="${pinned_core_commit:-${CORE_REVISION}}"
  echo "Fetching sing-box schema.json (${CORE_REPOSITORY_URL} @ ${core_target})..."

  git init -q "${temporary_directory}/sing-box"
  git -C "${temporary_directory}/sing-box" remote add origin "${CORE_REPOSITORY_URL}"
  git -C "${temporary_directory}/sing-box" sparse-checkout init --cone
  git -C "${temporary_directory}/sing-box" sparse-checkout set docs
  git -C "${temporary_directory}/sing-box" fetch --depth 1 --filter=blob:none origin "${core_target}"
  git -C "${temporary_directory}/sing-box" checkout -q FETCH_HEAD

  core_commit="$(git -C "${temporary_directory}/sing-box" rev-parse HEAD)"
  cp "${temporary_directory}/sing-box/docs/schema.json" "${staging_directory}/schema.json"
fi

# Guard against upstream layout changes silently wiping out the local snapshot.
required_files=(
  "content/translations/index.zh-Hans.mdx"
  "content/translations/changelog.zh-Hans.md"
  "content/docs/index.mdx"
  "schema.json"
)
for rel_path in "${required_files[@]}"; do
  if [[ ! -f "${staging_directory}/${rel_path}" ]]; then
    echo "Error: expected file missing in fetched snapshot: ${rel_path}" >&2
    exit 1
  fi
done

rm -rf "${DESTINATION}/upstream"
mv "${staging_directory}" "${DESTINATION}/upstream"
cp "${temporary_directory}/docs/LICENSE" "${DESTINATION}/LICENSE"

{
  printf 'SagerNet/sing-box.sagernet.org@%s\n' "${docs_commit}"
  if [[ -n "${core_commit}" ]]; then
    printf 'SagerNet/sing-box@%s\n' "${core_commit}"
  fi
} > "${DESTINATION}/SOURCE"

echo "Updated sing-box documentation to ${docs_commit}${core_commit:+ (schema from ${core_commit})}."
