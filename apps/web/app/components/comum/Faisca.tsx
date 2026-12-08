/**
 * Faísca, o vagalume, na ilustração completa do Sistema Visual (Figma Make): halo, raios de luz,
 * asas, élitros, abdômen, tórax, braços e o rosto de cada estado.
 * É decorativo (`aria-hidden`); o significado vem sempre do texto do balão.
 */

export type EstadoFaisca = "idle" | "happy" | "guiding" | "thinking" | "alert";

function Antenas({ estado }: { estado: EstadoFaisca }) {
  const alerta = estado === "alert";
  return (
    <g className="faisca-antennae">
      <path d={alerta ? "M40 15 38 3" : "M39 15C35 9 30 7 27 6"} />
      <path d={alerta ? "M56 15 58 3" : "M57 15C61 9 66 7 69 6"} />
      <circle cx={alerta ? 38 : 27} cy={alerta ? 3 : 6} r="3" />
      <circle cx={alerta ? 58 : 69} cy={alerta ? 3 : 6} r="3" />
    </g>
  );
}

function Olhos({ estado }: { estado: EstadoFaisca }) {
  if (estado === "happy") {
    return (
      <g className="faisca-happy-face">
        <path d="M32 29c3-5 8-5 11 0M53 29c3-5 8-5 11 0" />
        <path className="faisca-happy-mouth" d="M39 38c5 6 13 6 18 0Z" />
      </g>
    );
  }
  const guiando = estado === "guiding";
  const pensando = estado === "thinking";
  const esquerda = guiando ? 41.5 : pensando ? 40 : 39;
  const direita = guiando ? 58.5 : pensando ? 56.5 : 57;
  const altura = guiando || pensando ? 25.5 : 28;
  return (
    <g>
      <circle className="faisca-eye-white" cx="38.5" cy="27.5" r="8" />
      <circle className="faisca-eye-white" cx="57.5" cy="27.5" r="8" />
      <circle className="faisca-pupil" cx={esquerda} cy={altura} r="4.5" />
      <circle className="faisca-pupil" cx={direita} cy={altura} r="4.5" />
      <circle className="faisca-eye-shine" cx={esquerda - 1.5} cy={altura - 1.5} r="1.3" />
      <circle className="faisca-eye-shine" cx={direita - 1.5} cy={altura - 1.5} r="1.3" />
    </g>
  );
}

function Rosto({ estado }: { estado: EstadoFaisca }) {
  return (
    <>
      <Olhos estado={estado} />
      <circle className="faisca-cheek" cx="27.5" cy="37" r="3.3" />
      <circle className="faisca-cheek" cx="68.5" cy="37" r="3.3" />
      {estado === "alert" ? (
        <>
          <path className="faisca-brow" d="M31 18c4-3 8-3 12-1M53 17c4-2 8-2 12 1" />
          <circle className="faisca-alert-mouth" cx="48" cy="39" r="2.8" />
        </>
      ) : estado === "thinking" ? (
        <>
          <path className="faisca-brow" d="M31 20c4-3 8-3 11-1M54 17c4-2 8-1 11 2" />
          <path className="faisca-mouth" d="M41 40c3-3 5 3 8 0s5 3 7 0" />
        </>
      ) : estado !== "happy" ? (
        <path className="faisca-mouth" d="M41 39c4 4 10 4 14 0" />
      ) : null}
    </>
  );
}

function Bracos({ estado }: { estado: EstadoFaisca }) {
  if (estado === "guiding") {
    return (
      <g className="faisca-limbs">
        <path d="M34 52C25 52 21 58 17 62" />
        <circle cx="16" cy="63" r="2.7" />
        <path d="M62 52C71 48 74 36 79 30" />
        <circle cx="80" cy="29" r="2.7" />
        <g className="faisca-hand-rays">
          <path d="m83 24 5-3M85 29h6M82 20l2-5" />
        </g>
      </g>
    );
  }
  return (
    <g className="faisca-limbs">
      <path d="M34 52C25 53 21 59 17 62" />
      <circle cx="16" cy="63" r="2.7" />
      <path d="M62 52c9 1 13 7 17 10" />
      <circle cx="80" cy="63" r="2.7" />
    </g>
  );
}

function DetalheDoEstado({ estado }: { estado: EstadoFaisca }) {
  if (estado === "happy") {
    return (
      <g className="faisca-check-seal">
        <circle cx="79" cy="17" r="10" />
        <path d="m74 17 3.5 3.5L84 14" />
      </g>
    );
  }
  if (estado === "thinking") {
    return (
      <g className="faisca-question">
        <path d="M70 5h17a5 5 0 0 1 5 5v13a5 5 0 0 1-5 5h-8l-5 5v-5h-4a5 5 0 0 1-5-5V10a5 5 0 0 1 5-5Z" />
        <path d="M75 12c1-5 10-5 10 1 0 4-5 3-5 7M80 24v.2" />
      </g>
    );
  }
  return null;
}

export function Faisca({ estado, mensagem }: { estado: EstadoFaisca; mensagem: string }) {
  return (
    <figure className={`faisca faisca--${estado}`}>
      <svg className="faisca-illustration" viewBox="0 0 96 96" aria-hidden="true" focusable="false">
        <ellipse className="faisca-halo" cx="48" cy="70" rx="25" ry="24" />
        <g className="faisca-light-rays">
          <path
            d={estado === "alert"
              ? "M48 87v9M39 87l-3 8M57 87l3 8M32 84l-6 7M64 84l6 7"
              : "M48 91v5M40 90l-2 5M56 90l2 5M33 87l-4 4M63 87l4 4"}
          />
        </g>
        <g className="faisca-wings">
          <path d="M39 50C28 43 15 46 13 57c-2 10 9 15 25 8Z" />
          <path d="M57 50c11-7 24-4 26 7 2 10-9 15-25 8Z" />
        </g>
        <g className="faisca-elytra">
          <path d="M43 47C33 40 20 39 16 46c-4 8 7 14 25 14Z" />
          <path d="M53 47c10-7 23-8 27-1 4 8-7 14-25 14Z" />
        </g>
        <g className="faisca-legs">
          <path d="M42 81c-4 5-7 7-11 9M54 81c4 5 7 7 11 9" />
          <circle cx="30" cy="90" r="2.4" />
          <circle cx="66" cy="90" r="2.4" />
        </g>
        <g className="faisca-abdomen-body">
          <ellipse className="faisca-abdomen" cx="48" cy="69" rx="16.5" ry="21" />
          <path className="faisca-abdomen-segment" d="M33 67c9 4 21 4 30 0" />
          <ellipse className="faisca-abdomen-highlight" cx="43" cy="60" rx="5" ry="8" />
        </g>
        <ellipse className="faisca-thorax" cx="48" cy="49" rx="10" ry="9" />
        <Bracos estado={estado} />
        <g className="faisca-head-group" transform={estado === "thinking" ? "rotate(-6 48 31)" : undefined}>
          <Antenas estado={estado} />
          <circle className="faisca-head" cx="48" cy="29" r="22" />
          <Rosto estado={estado} />
        </g>
        <DetalheDoEstado estado={estado} />
      </svg>
      <figcaption className="faisca-speech">{mensagem}</figcaption>
    </figure>
  );
}
