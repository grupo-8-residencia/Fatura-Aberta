import { FORMATOS_FOTO, FOTO_TAMANHO_MAXIMO_BYTES } from "./api";

const FORMATOS_HEIF = ["image/heic", "image/heif", "image/heic-sequence", "image/heif-sequence"];
export const ACEITAR_FOTO = [...FORMATOS_FOTO, ...FORMATOS_HEIF, ".heic", ".heif"].join(",");

/** Faz a rotação EXIF na decodificação e remove EXIF/GPS ao rasterizar antes do envio. */
export async function prepararFoto(arquivo: File): Promise<File> {
  const heif = FORMATOS_HEIF.includes(arquivo.type) ||
    (arquivo.type === "" && /\.hei[cf]$/i.test(arquivo.name));
  const compreendido = FORMATOS_FOTO.includes(arquivo.type) ||
    (arquivo.type === "" && /\.(?:jpe?g|png|webp)$/i.test(arquivo.name));
  if (!heif && !compreendido) {
    throw new Error("Use JPG, PNG, WEBP ou uma foto HEIC que o navegador consiga abrir.");
  }
  if (!arquivo.size || arquivo.size > FOTO_TAMANHO_MAXIMO_BYTES) {
    throw new Error("Escolha uma foto de até 10 MB com a fatura legível.");
  }
  const url = URL.createObjectURL(arquivo);
  const imagem = new Image();
  try {
    imagem.src = url;
    await imagem.decode();
    if (!imagem.naturalWidth || imagem.naturalWidth * imagem.naturalHeight > 48_000_000) {
      throw new Error("A resolução da foto excede a capacidade de leitura. Recorte a página e tente novamente.");
    }
    const escala = Math.min(1, 3200 / Math.max(imagem.naturalWidth, imagem.naturalHeight));
    const tela = document.createElement("canvas");
    tela.width = Math.max(1, Math.round(imagem.naturalWidth * escala));
    tela.height = Math.max(1, Math.round(imagem.naturalHeight * escala));
    const ctx = tela.getContext("2d", { alpha: false });
    if (!ctx) throw new Error("Não foi possível preparar a imagem neste navegador.");
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, tela.width, tela.height);
    ctx.drawImage(imagem, 0, 0, tela.width, tela.height);
    const jpeg = await new Promise<Blob | null>(resolve => tela.toBlob(resolve, "image/jpeg", 0.92));
    if (!jpeg || jpeg.size > FOTO_TAMANHO_MAXIMO_BYTES) throw new Error("A foto preparada excedeu o limite. Recorte a página ou envie o PDF.");
    return new File([jpeg], "fatura.jpg", { type: jpeg.type });
  } catch (erro) {
    if (erro instanceof DOMException) {
      throw new Error(heif
        ? "Este navegador não consegue abrir esta foto HEIC. Escolha JPG, use o Safari atualizado ou envie o PDF."
        : "Não foi possível abrir a imagem. Escolha outra foto ou envie o PDF.");
    }
    throw erro;
  } finally {
    URL.revokeObjectURL(url);
    imagem.removeAttribute("src");
  }
}
