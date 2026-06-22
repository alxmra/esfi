<script>
  import { store } from "../lib/store.svelte.js";

  let text = $state("");

  function submit(e) {
    e.preventDefault();
    if (!text.trim()) return;
    store.submit(text);
    text = "";
  }
</script>

<form class="composer" autocomplete="off" onsubmit={submit}>
  <input type="text" placeholder="Escreva a sua mensagem..." aria-label="Mensagem" bind:value={text} />
  <button type="submit">Enviar</button>
</form>
