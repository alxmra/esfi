<script>
  import { onMount } from "svelte";
  import { store } from "./lib/store.svelte.js";
  import Identity from "./components/Identity.svelte";
  import ConversationList from "./components/ConversationList.svelte";
  import Chat from "./components/Chat.svelte";
  import Composer from "./components/Composer.svelte";
  import AlertsPanel from "./components/AlertsPanel.svelte";
  import AdminPanel from "./components/AdminPanel.svelte";
  import StorePanel from "./components/StorePanel.svelte";

  onMount(() => {
    if (store.user) store.start(store.user);
  });

  const active = $derived(store.active);
</script>

<div class="shell">
  {#if store.user}
    <aside class="admin-drawer" class:open={store.adminOpen}>
      <AdminPanel />
    </aside>
  {/if}

  <main class="app">
    <header class="app-header">
      <div class="header-top">
        <h1>Centro Comercial</h1>
        {#if store.user}
          <button type="button" class="admin-toggle" onclick={() => store.toggleAdmin()}>
            {store.adminOpen ? "Fechar Admin" : "Admin"}
          </button>
        {/if}
      </div>

      {#if store.user}
        <p class="session">
          Sessao: <span>{store.user}</span>
          <button type="button" class="link" onclick={() => store.reset()}>mudar</button>
        </p>

        <nav class="views">
          <button type="button" class="view-tab" class:is-active={store.view === "chat"}
            onclick={() => store.setView("chat")}>Assistente</button>
          <button type="button" class="view-tab" class:is-active={store.view === "alertas"}
            onclick={() => store.setView("alertas")}>
            Alertas{store.alertCount ? ` (${store.alertCount})` : ""}
          </button>
        </nav>

        {#if store.view === "chat" && active && active.kind === "tour"}
          <p class="zone">Zona atual: <span>{active.lastRoom || "-"}</span></p>
        {/if}
      {/if}
    </header>

    {#if !store.user}
      <Identity />
    {:else if store.view === "alertas"}
      <AlertsPanel />
      <p class="hint">{store.hint}</p>
    {:else}
      <ConversationList />
      <Chat />
      <Composer />
      <p class="hint">{store.hint}</p>
    {/if}
  </main>

  {#if store.user && store.storePanel}
    <aside class="store-drawer open">
      <StorePanel />
    </aside>
  {/if}
</div>
