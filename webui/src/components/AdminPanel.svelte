<script>
  import { store } from "../lib/store.svelte.js";

  let carplate = $state("");
  let target = $state("");
  let mensagem = $state("");
  let perdido = $state("");
  let occArea = $state("Praça de Alimentação (Piso 2)");
  let occN = $state("");
  let agDia = $state("Segunda");
  let agHora = $state("");
  let agTitulo = $state("");
  let agLocal = $state("");

  const AREAS = [
    "Praça de Alimentação (Piso 2)",
    "Esplanada interior (Piso 2)",
    "Zona de mesas central (Piso 2)",
    "Terraço com mesas (Piso 3)",
  ];
  const DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"];

  function paging() {
    store.adminPaging(carplate.trim(), target.trim());
    carplate = "";
    target = "";
  }
  function broadcast() {
    if (!mensagem.trim()) return;
    store.adminBroadcast(mensagem.trim());
    mensagem = "";
  }
  function lostFound() {
    if (!perdido.trim()) return;
    store.adminPerdido(perdido.trim());
    perdido = "";
  }
  function setOcc() {
    if (!occN.trim()) return;
    store.adminOcupacao(occArea, occN.trim());
    occN = "";
  }
  function addEvent() {
    if (!agTitulo.trim()) return;
    store.adminAgenda(agDia, agHora.trim(), agTitulo.trim(), agLocal.trim());
    agHora = "";
    agTitulo = "";
    agLocal = "";
  }
</script>

<div class="admin">
  <h2>Consola de Admin</h2>
  <p class="admin-note">
    Os eventos publicam avisos no canal de Alertas (servidor para clientes).
  </p>

  <section class="admin-block">
    <h3>Chamada por matricula</h3>
    <input type="text" placeholder="Matricula (ex.: 12-AB-34)" bind:value={carplate} />
    <input type="text" placeholder="Destino (opcional)" bind:value={target} />
    <button type="button" onclick={paging}>Publicar chamada</button>
  </section>

  <section class="admin-block">
    <h3>Aviso geral</h3>
    <input type="text" placeholder="Mensagem do aviso" bind:value={mensagem} />
    <button type="button" onclick={broadcast}>Publicar aviso</button>
  </section>

  <section class="admin-block">
    <h3>Perdidos e achados</h3>
    <input type="text" placeholder="Item / mensagem" bind:value={perdido} />
    <button type="button" onclick={lostFound}>Publicar</button>
  </section>

  <section class="admin-block">
    <h3>Ocupacao de area</h3>
    <select bind:value={occArea}>
      {#each AREAS as a}<option value={a}>{a}</option>{/each}
    </select>
    <input type="text" placeholder="Nr de pessoas" bind:value={occN} />
    <button type="button" onclick={setOcc}>Definir ocupacao</button>
  </section>

  <section class="admin-block">
    <h3>Agenda semanal</h3>
    <select bind:value={agDia}>
      {#each DIAS as d}<option value={d}>{d}</option>{/each}
    </select>
    <input type="text" placeholder="Hora (ex.: 18h00)" bind:value={agHora} />
    <input type="text" placeholder="Titulo do evento" bind:value={agTitulo} />
    <input type="text" placeholder="Local (opcional)" bind:value={agLocal} />
    <button type="button" onclick={addEvent}>Adicionar evento</button>
  </section>

  <section class="admin-block">
    <h3>Eventos do edificio</h3>
    <button type="button" onclick={() => store.adminEmergencia()}>Acionar evacuacao</button>
    <button type="button" class="danger" onclick={() => store.adminClear()}>Limpar alertas</button>
  </section>
</div>
