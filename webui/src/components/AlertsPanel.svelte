<script>
  import { store } from "../lib/store.svelte.js";
  import { formatText } from "../lib/format.js";
</script>

<section class="chat alerts-feed" aria-live="polite">
  <div class="alerts-head">
    <span>Canal de Alertas - avisos do edificio</span>
    <button type="button" class="link" onclick={() => store.refreshAlerts()}>atualizar</button>
  </div>

  {#if store.alerts.length === 0}
    <p class="alerts-empty">Sem avisos ativos de momento.</p>
  {:else}
    {#each store.alerts as a, i (i)}
      <div class="msg bot">
        {#if a.text}
          <div class="bubble">{@html formatText(a.text)}</div>
        {/if}
        {#if a.buttons && a.buttons.length}
          <div class="buttons">
            {#each a.buttons as b}
              <button type="button" onclick={() => store.onAlertButton(b)}>{b.title}</button>
            {/each}
          </div>
        {/if}
      </div>
    {/each}
  {/if}
</section>
