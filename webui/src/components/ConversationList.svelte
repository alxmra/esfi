<script>
  import { store } from "../lib/store.svelte.js";

  const meta = (c) => `${c.lastRoom || "-"} - ${store.msgCount(c)} msg`;
</script>

<nav class="conversations" aria-label="As minhas conversas">
  <div class="conversations-head">
    <span>As minhas conversas</span>
    <button type="button" class="link" onclick={() => store.newConversation()}>
      + Nova conversa
    </button>
  </div>
  <div class="conv-list">
    {#each store.conversations as c (c.id)}
      <button
        type="button"
        class="conv-item"
        class:is-active={c.id === store.activeId}
        onclick={() => store.switchTo(c.id)}
      >
        <span class="conv-name">{c.label}</span>
        <span class="conv-meta">{meta(c)}</span>
      </button>
    {/each}
  </div>
</nav>
