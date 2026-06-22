<script>
  import { store } from "../lib/store.svelte.js";
  import { formatText } from "../lib/format.js";

  const active = $derived(store.active);

  let box = $state(null);

  // Auto-scroll para o fim sempre que o histórico da conversa ativa muda
  $effect(() => {
    const _ = active?.history.length;
    if (box) box.scrollTop = box.scrollHeight;
  });
</script>

<section class="chat" bind:this={box} aria-live="polite">
  {#if active}
    {#each active.history as m, i (i)}
      {#if m.role === "system"}
        <div class="sysline">{m.text}</div>
      {:else}
        <div class="msg {m.role}">
          {#if m.role === "bot"}
            <div class="meta">{active.label}</div>
          {/if}
          {#if m.text}
            <div class="bubble">{@html formatText(m.text)}</div>
          {/if}
          {#if m.buttons && m.buttons.length}
            <div class="buttons">
              {#each m.buttons as b}
                <button type="button" onclick={() => store.onButton(b)}>{b.title}</button>
              {/each}
            </div>
          {/if}
        </div>
      {/if}
    {/each}
  {/if}
</section>
