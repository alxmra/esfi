<script>
  import { store } from "../lib/store.svelte.js";

  const panel = $derived(store.storePanel);
  const isAreas = $derived(panel?.tipo === "areas");
  const initial = $derived(panel?.loja?.[0] || "?");
  const pct = (a) => (a.capacidade ? Math.min(100, Math.round((a.ocupacao / a.capacidade) * 100)) : 0);
</script>

{#if panel}
  {#if isAreas}
    <div class="store">
      <h2>{panel.titulo || "Áreas de mesas"}</h2>
      <p class="store-desc">Ocupação atual. Clique para reservar nessa área.</p>
      <ul class="store-items">
        {#each panel.areas as a (a.nome)}
          <li>
            <button type="button" class="area-item" onclick={() => store.panelPick(a.nome)}>
              <span class="area-top">
                <span class="item-name">{a.nome}</span>
                <span class="item-price">{a.livre} livres</span>
              </span>
              <span class="area-bar"><span class="area-fill" style="width:{pct(a)}%"></span></span>
              <span class="area-sub">{a.ocupacao}/{a.capacidade} lugares</span>
            </button>
          </li>
        {/each}
      </ul>
    </div>
  {:else}
    <div class="store">
      <div class="store-pic">
        {#if panel.imagem}
          <img src={panel.imagem} alt={panel.loja} />
        {:else}
          <span class="store-initial">{initial}</span>
        {/if}
      </div>
      <h2>{panel.loja}</h2>
      <p class="store-desc">{panel.descricao}</p>

      <h3>Artigos</h3>
      <ul class="store-items">
        {#each panel.items as it (it.nome)}
          <li>
            <button type="button" class="store-item" onclick={() => store.panelPick(it.nome)}>
              <span class="item-name">{it.nome}</span>
              <span class="item-price">{it.preco.toFixed(2)} EUR</span>
            </button>
          </li>
        {/each}
      </ul>
      <p class="store-note">Clique num artigo para o escolher na compra.</p>
    </div>
  {/if}
{/if}
