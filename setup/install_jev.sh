#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
JEV_VERSION="${JEV_VERSION:-}"
ASSET="${JEV_ASSET:-jev-linux-x64.tar.gz}"
MODEL_ASSET="${JEV_MODEL_ASSET:-}"

if [[ -z "${JEV_VERSION}" || "${JEV_VERSION}" == "tbd" ]]; then
  echo "defina JEV_VERSION com a versão fixada em setup/VERSIONS.md" >&2
  exit 2
fi

expected_hash() {
  local asset="$1"
  awk -v asset="${asset}" '$2 == asset || $2 == "*" asset {print $1; exit}' \
    "${ROOT}/setup/checksums.txt"
}

verify() {
  local file="$1" asset="$2" expected actual
  expected="$(expected_hash "${asset}")"
  if [[ -n "${expected}" ]]; then
    actual="$(sha256sum "${file}" | awk '{print $1}')"
    if [[ "${actual}" != "${expected}" ]]; then
      echo "checksum não confere para ${asset}" >&2
      exit 3
    fi
  else
    echo "aviso: ${asset} sem checksum em setup/checksums.txt" >&2
  fi
}

download() {
  local asset="$1" target="$2"
  local url="https://github.com/feder-cr/jev/releases/download/${JEV_VERSION}/${asset}"
  echo "baixando ${url}"
  curl --fail --location --output "${target}" "${url}"
}

install_binary() {
  if [[ -x "${ROOT}/bin/jev" && "${JEV_FORCE:-0}" != "1" ]]; then
    echo "Jev já instalado em ${ROOT}/bin/jev (use JEV_FORCE=1 para reinstalar)"
    return 0
  fi

  mkdir -p "${ROOT}/bin"
  local tmp archive found
  tmp="$(mktemp -d)"
  archive="${tmp}/${ASSET}"
  download "${ASSET}" "${archive}"
  verify "${archive}" "${ASSET}"

  case "${ASSET}" in
    *.tar.gz|*.tgz) tar -xzf "${archive}" -C "${tmp}" ;;
    *.tar.xz) tar -xJf "${archive}" -C "${tmp}" ;;
    *.zip) unzip -oq "${archive}" -d "${tmp}" ;;
    *)
      echo "formato de asset não suportado: ${ASSET}" >&2
      rm -rf "${tmp}"
      exit 4
      ;;
  esac

  found="$(find "${tmp}" -type f -name jev -perm -u+x | head -n 1 || true)"
  if [[ -z "${found}" ]]; then
    found="$(find "${tmp}" -type f -name jev | head -n 1 || true)"
  fi
  if [[ -z "${found}" ]]; then
    echo "binário jev não encontrado em ${ASSET}" >&2
    rm -rf "${tmp}"
    exit 4
  fi

  # The release folder is self-contained: the binary plus its OpenVINO/TBB
  # shared libraries and licenses. Copy the whole folder next to bin/jev.
  cp -a "$(dirname "${found}")/." "${ROOT}/bin/"
  chmod +x "${ROOT}/bin/jev"
  rm -rf "${tmp}"
  echo "Jev ${JEV_VERSION} instalado em ${ROOT}/bin/jev"
}

install_model() {
  if [[ -z "${MODEL_ASSET}" ]]; then
    echo "modelo não baixado; defina JEV_MODEL_ASSET para baixar (ex.: jevos-v5-openvino-int8.zip)" >&2
    return 0
  fi
  if [[ -f "${ROOT}/bin/model/model.json" && "${JEV_FORCE:-0}" != "1" ]]; then
    echo "modelo já presente em ${ROOT}/bin/model (use JEV_FORCE=1 para reinstalar)"
    return 0
  fi

  mkdir -p "${ROOT}/bin"
  local tmp archive
  tmp="$(mktemp -d)"
  archive="${tmp}/${MODEL_ASSET}"
  download "${MODEL_ASSET}" "${archive}"
  verify "${archive}" "${MODEL_ASSET}"
  case "${MODEL_ASSET}" in
    *.zip) unzip -oq "${archive}" -d "${ROOT}/bin" ;;
    *)
      echo "formato de modelo não suportado: ${MODEL_ASSET}" >&2
      rm -rf "${tmp}"
      exit 4
      ;;
  esac
  rm -rf "${tmp}"
  if [[ ! -f "${ROOT}/bin/model/model.json" ]]; then
    echo "modelo extraído, mas ${ROOT}/bin/model/model.json não existe" >&2
    exit 4
  fi
  echo "modelo ${MODEL_ASSET} instalado em ${ROOT}/bin/model"
}

install_binary
install_model
