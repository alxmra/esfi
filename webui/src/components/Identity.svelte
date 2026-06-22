<script>
  import { store } from "../lib/store.svelte.js";

  let name = $state("");

  function submit(e) {
    e.preventDefault();
    if (name.trim()) store.start(name);
  }
</script>

<form class="identity" autocomplete="off" onsubmit={submit}>
  <label for="username">Como se chama?</label>
  <div class="identity-row">
    <input id="username" type="text" placeholder="O seu nome" bind:value={name} />
    <button type="submit">Entrar</button>
  </div>
  <p class="hint">Usado para separar as suas conversas no sistema (sender_id por utilizador).</p>
</form>
