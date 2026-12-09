import type { ReactNode } from "react";

/** Faísca, o vagalume. A ilustração é decorativa; o balão carrega a mensagem. */

export type EstadoFaisca = "idle" | "happy" | "guiding" | "thinking" | "alert";

function Antenas({ estado }: { estado: EstadoFaisca }) {
  const alerta = estado === "alert";
  return (
    <g className="faisca-antennae">
      <path d={alerta ? "M66 26C62 16 62 10 64 5" : "M61 25C55 14 47 10 40 9"} />
      <path d={alerta ? "M94 26c4-10 4-16 2-21" : "M99 25c6-11 14-15 21-16"} />
      <circle cx={alerta ? 64 : 40} cy={alerta ? 5 : 9} r="7" />
      <circle cx={alerta ? 96 : 120} cy={alerta ? 5 : 9} r="7" />
      <circle className="faisca-antenna-shine" cx={alerta ? 62 : 38} cy={alerta ? 3 : 7} r="2" />
      <circle className="faisca-antenna-shine" cx={alerta ? 94 : 118} cy={alerta ? 3 : 7} r="2" />
    </g>
  );
}

function Olhos({ estado }: { estado: EstadoFaisca }) {
  if (estado === "happy") {
    return (
      <g className="faisca-happy-face">
        <path d="M48 56c5-8 14-8 19 0M93 56c5-8 14-8 19 0" />
        <path className="faisca-happy-mouth" d="M66 76c9 12 21 12 29 0Z" />
      </g>
    );
  }
  const guiando = estado === "guiding";
  const pensando = estado === "thinking";
  const esquerda = guiando ? 62 : pensando ? 59 : 57;
  const direita = guiando ? 105 : pensando ? 101 : 103;
  const altura = guiando || pensando ? 53 : 59;
  return (
    <g>
      <ellipse className="faisca-eye-white" cx="57" cy="58" rx="18" ry="22" />
      <ellipse className="faisca-eye-white" cx="103" cy="58" rx="18" ry="22" />
      <circle className="faisca-pupil" cx={esquerda} cy={altura} r="10" />
      <circle className="faisca-pupil" cx={direita} cy={altura} r="10" />
      <circle className="faisca-eye-shine" cx={esquerda - 3} cy={altura - 4} r="3.5" />
      <circle className="faisca-eye-shine" cx={direita - 3} cy={altura - 4} r="3.5" />
      <circle className="faisca-eye-glint" cx={esquerda + 4} cy={altura + 5} r="1.8" />
      <circle className="faisca-eye-glint" cx={direita + 4} cy={altura + 5} r="1.8" />
    </g>
  );
}

function Rosto({ estado }: { estado: EstadoFaisca }) {
  return (
    <>
      <Olhos estado={estado} />
      <ellipse className="faisca-cheek" cx="39" cy="76" rx="7" ry="4" />
      <ellipse className="faisca-cheek" cx="121" cy="76" rx="7" ry="4" />
      {estado === "alert" ? (
        <>
          <path className="faisca-brow" d="M43 39c8-7 17-5 23 1M94 40c7-6 16-7 23 0" />
          <ellipse className="faisca-alert-mouth" cx="80" cy="80" rx="6" ry="8" />
        </>
      ) : estado === "thinking" ? (
        <>
          <path className="faisca-brow" d="M43 42c8-7 16-7 23-1M94 37c8-5 16-3 21 4" />
          <path className="faisca-mouth" d="M69 82c5-5 8 5 13 0s9 5 13 0" />
        </>
      ) : estado !== "happy" ? (
        <path className="faisca-mouth" d="M67 79c8 10 19 10 27 0" />
      ) : null}
    </>
  );
}

function Bracos({ estado }: { estado: EstadoFaisca }) {
  if (estado === "guiding") {
    return (
      <g className="faisca-limbs">
        <path d="M56 105C43 104 38 116 32 124" />
        <circle cx="30" cy="126" r="5" />
        <path d="M104 105c14-6 22-20 29-30" />
        <circle cx="135" cy="72" r="5" />
        <g className="faisca-hand-rays">
          <path d="m139 65 8-5M141 72h10M136 61l3-9" />
        </g>
      </g>
    );
  }
  return (
    <g className="faisca-limbs">
      <path d="M56 106c-13 2-19 12-25 19" />
      <circle cx="29" cy="127" r="5" />
      <path d="M104 106c13 2 19 12 25 19" />
      <circle cx="131" cy="127" r="5" />
    </g>
  );
}

function DetalheDoEstado({ estado }: { estado: EstadoFaisca }) {
  if (estado === "happy") {
    return (
      <g className="faisca-check-seal">
        <circle cx="137" cy="33" r="14" />
        <path d="m130 33 5 5 9-10" />
      </g>
    );
  }
  if (estado === "thinking") {
    return (
      <g className="faisca-question">
        <path d="M126 14h20a7 7 0 0 1 7 7v20a7 7 0 0 1-7 7h-8l-7 7v-7h-5a7 7 0 0 1-7-7V21a7 7 0 0 1 7-7Z" />
        <path d="M130 25c2-7 13-7 13 1 0 6-7 5-7 11M136 42v.3" />
      </g>
    );
  }
  return null;
}

export function Faisca({ estado, mensagem }: { estado: EstadoFaisca; mensagem: ReactNode }) {
  return (
    <figure className={`faisca faisca--${estado}`}>
      <svg className="faisca-illustration" viewBox="0 0 160 180" aria-hidden="true" focusable="false">
        <defs>
          <radialGradient id="faisca-head-3d" cx="34%" cy="24%" r="78%">
            <stop offset="0%" stopColor="#805c42" />
            <stop offset="42%" stopColor="#4b3325" />
            <stop offset="78%" stopColor="#2d1d15" />
            <stop offset="100%" stopColor="#190f0b" />
          </radialGradient>
          <radialGradient id="faisca-abdomen-3d" cx="38%" cy="25%" r="76%">
            <stop offset="0%" stopColor="#fff3a8" />
            <stop offset="28%" stopColor="#ffd447" />
            <stop offset="68%" stopColor="#f3a20c" />
            <stop offset="100%" stopColor="#b75b00" />
          </radialGradient>
          <radialGradient id="faisca-glow-3d" cx="42%" cy="34%" r="70%">
            <stop offset="0%" stopColor="#ffffff" stopOpacity=".96" />
            <stop offset="42%" stopColor="#fff1a6" stopOpacity=".82" />
            <stop offset="100%" stopColor="#ffc21c" stopOpacity=".12" />
          </radialGradient>
          <radialGradient id="faisca-bulb-3d" cx="35%" cy="28%" r="70%">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="25%" stopColor="#fff3a0" />
            <stop offset="67%" stopColor="#ffbd1f" />
            <stop offset="100%" stopColor="#e17e00" />
          </radialGradient>
          <linearGradient id="faisca-wing-3d" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#e5fff5" stopOpacity=".96" />
            <stop offset="48%" stopColor="#8cebc9" stopOpacity=".82" />
            <stop offset="100%" stopColor="#39b88c" stopOpacity=".68" />
          </linearGradient>
          <linearGradient id="faisca-eye-3d" x1="25%" y1="10%" x2="72%" y2="92%">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="72%" stopColor="#f8f5ed" />
            <stop offset="100%" stopColor="#d8d1c5" />
          </linearGradient>
          <radialGradient id="faisca-pupil-3d" cx="32%" cy="24%" r="72%">
            <stop offset="0%" stopColor="#554438" />
            <stop offset="42%" stopColor="#1c1714" />
            <stop offset="100%" stopColor="#050403" />
          </radialGradient>
          <filter id="faisca-shadow-3d" x="-30%" y="-25%" width="160%" height="170%">
            <feDropShadow dx="0" dy="5" stdDeviation="4" floodColor="#120b06" floodOpacity=".42" />
          </filter>
          <filter id="faisca-glow-filter" x="-100%" y="-100%" width="300%" height="300%">
            <feGaussianBlur stdDeviation="3" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
        <ellipse className="faisca-halo" cx="80" cy="124" rx="45" ry="48" />
        <g className="faisca-light-rays">
          <path
            d={estado === "alert"
              ? "M80 163v14M62 158l-7 14M98 158l7 14M47 149l-12 10M113 149l12 10"
              : "M80 168v9M63 163l-4 9M97 163l4 9M49 154l-8 7M111 154l8 7"}
          />
        </g>
        <ellipse className="faisca-ground-shadow" cx="80" cy="172" rx="39" ry="6" />
        <g className="faisca-character">
          <g className="faisca-wings">
            <path d="M60 99C41 82 17 82 12 99c-4 15 15 22 45 16Z" />
            <path d="M100 99c19-17 43-17 48 0 4 15-15 22-45 16Z" />
            <path d="M58 116c-21-7-39 2-37 17 2 14 20 16 39 1Z" />
            <path d="M102 116c21-7 39 2 37 17-2 14-20 16-39 1Z" />
            <path className="faisca-wing-detail" d="M48 98 24 104M49 118l-20 13M112 98l24 6M111 118l20 13" />
          </g>
          <g className="faisca-legs">
            <path d="M68 151c-4 9-8 13-16 17M92 151c4 9 8 13 16 17" />
            <ellipse cx="48" cy="169" rx="9" ry="5" />
            <ellipse cx="112" cy="169" rx="9" ry="5" />
          </g>
          <g className="faisca-abdomen-body">
            <ellipse className="faisca-abdomen" cx="80" cy="125" rx="31" ry="39" />
            <ellipse className="faisca-abdomen-glow" cx="80" cy="123" rx="19" ry="24" />
            <ellipse className="faisca-abdomen-reflection" cx="68" cy="105" rx="10" ry="7" />
            <circle className="faisca-abdomen-highlight" cx="72" cy="113" r="7" />
            <circle className="faisca-abdomen-spark" cx="61" cy="132" r="3" />
            <circle className="faisca-abdomen-spark" cx="66" cy="140" r="2" />
          </g>
          <Bracos estado={estado} />
          <g className="faisca-head-group" transform={estado === "thinking" ? "rotate(-6 80 58)" : undefined}>
            <Antenas estado={estado} />
            <ellipse className="faisca-head" cx="80" cy="59" rx="46" ry="43" />
            <ellipse className="faisca-head-highlight" cx="65" cy="37" rx="24" ry="13" />
            <Rosto estado={estado} />
          </g>
          <DetalheDoEstado estado={estado} />
        </g>
      </svg>
      <figcaption className="faisca-speech">{mensagem}</figcaption>
    </figure>
  );
}
