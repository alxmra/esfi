// Converte o markdown simples do Rasa em HTML seguro para as bolhas de chat.
// Escapa sempre o HTML primeiro (o texto pode conter nomes/avisos livres),
// depois aplica *negrito*. As quebras de linha ficam por conta do CSS
// (white-space: pre-wrap na bolha).
const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

export function formatText(text) {
  if (!text) return "";
  const safe = String(text).replace(/[&<>"']/g, (c) => ESC[c]);
  return safe.replace(/\*([^*\n]+)\*/g, "<strong>$1</strong>");
}
