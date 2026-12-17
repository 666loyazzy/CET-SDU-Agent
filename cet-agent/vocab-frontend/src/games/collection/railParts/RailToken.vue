<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    shape:
      | 'sign'
      | 'engine'
      | 'car'
      | 'bag'
      | 'seal'
      | 'meet'
      | 'house'
      | 'lamp'
      | 'cart'
      | 'van'
      | 'mail'
    id?: number
    lit?: boolean
  }>(),
  { id: 0, lit: false }
)

const paint = computed(() => ['#317683', '#a73f48', '#415b95', '#667683'][props.id])
const cord = computed(() => ['#c8313e', '#1769b0', '#c3b79f', '#c8313e'][props.id])
const glass = computed(() => ['#fffde7', '#68f4a2', '#60ceff', '#ff746e'][props.id])
const ink = computed(() => (props.id % 2 ? '#225478' : '#a13635'))
</script>

<template>
  <svg viewBox="0 0 120 90" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg">
    <!-- Enamel signs hang from two brass hooks. -->
    <g v-if="shape === 'sign'">
      <path d="M27 3v21m66-21v21" stroke="#3a4854" stroke-width="8" />
      <path d="M26 2v21m66-21v21" stroke="#eba755" stroke-width="3" />
      <rect x="4" y="16" width="112" height="68" rx="10" fill="#10233f" />
      <rect
        x="5"
        y="13"
        width="110"
        height="66"
        rx="9"
        :fill="lit ? '#a13238' : '#184765'"
        stroke="#efb35c"
        stroke-width="3"
      />
      <rect x="10" y="18" width="100" height="56" rx="6" fill="none" stroke="#fff2ca" />
      <path d="M13 14h94q8 0 8 8v3L5 58V22q0-8 8-8" fill="#fff" opacity=".09" />
      <g v-for="x in [16, 104]" :key="x" fill="#ffc56b">
        <circle :cx="x" cy="24" r="2" />
        <circle :cx="x" cy="68" r="2" />
      </g>
      <text
        x="60"
        y="62"
        text-anchor="middle"
        font-size="48"
        font-weight="800"
        font-family="Georgia,serif"
        fill="#fff7d8"
      >
        {{ id + 2 }}
      </text>
      <path d="M22 46h14m48 0h14" stroke="#efc068" stroke-width="2" />
    </g>
    <g v-else-if="shape === 'engine' || shape === 'car'">
      <path d="M0 66h120M12 72h96" stroke="#18273e" stroke-width="5" />
      <path d="M5 58h110v10H5z" fill="#253f55" />
      <g v-for="x in [20, 40, 80, 100]" :key="x">
        <circle :cx="x" cy="74" r="10" fill="#16243c" stroke="#182b42" stroke-width="2" />
        <circle :cx="x" cy="74" r="7" fill="#354b63" stroke="#9cb3bc" stroke-width="1.5" />
        <circle :cx="x" cy="74" r="2.5" fill="#f4b664" />
      </g>
      <g v-if="shape === 'engine'">
        <path d="M10 64 1 79h20V65" fill="#ab3732" stroke="#1d2c40" stroke-width="2" />
        <path
          d="M21 44 18 22l-4-4V9h21v9l-4 4-2 22"
          fill="#263347"
          stroke="#17253e"
          stroke-width="2"
        />
        <path d="M14 12h21m-17 9h13m-11 5h5" stroke="#ffc469" stroke-width="3" />
        <path
          d="M39 34v-7a7 7 0 1 1 14 0v7m7 0v-5a5 5 0 1 1 10 0v5"
          fill="#c85d38"
          stroke="#202943"
          stroke-width="2"
        />
        <rect
          x="11"
          y="32"
          width="74"
          height="31"
          rx="11"
          fill="#b93637"
          stroke="#192a3e"
          stroke-width="2"
        />
        <path d="M19 54h60v7H19z" fill="#7e2831" />
        <path d="M27 37h47" stroke="#f77f4e" stroke-width="4" stroke-linecap="round" />
        <path d="M31 33v29m27-29v29" stroke="#ffbf63" stroke-width="3" />
        <path d="M12 32h9v31h-9q-7-16 0-31" fill="#243954" stroke="#192840" stroke-width="2" />
        <path d="M9 43h5v10H9a5 5 0 0 1 0-10" fill="#fff8b7" stroke="#fca852" stroke-width="2" />
        <path d="M74 12h38v50H74z" fill="#b63739" stroke="#202437" stroke-width="2" />
        <path d="M73 45h40v15H73z" fill="#872d35" />
        <rect
          x="80"
          y="18"
          width="25"
          height="22"
          rx="3"
          fill="#ffd275"
          stroke="#322d42"
          stroke-width="3"
        />
        <path d="m82 36 16-16h-8l-8 8" fill="#fff7bd" />
        <path d="M92 18v22" stroke="#453446" stroke-width="2" />
        <path d="M70 13V9q0-5 6-5h34q6 0 6 5v4z" fill="#24324a" />
        <path d="M69 8q1-6 8-6h32q7 0 8 6l-17-1-7 2-6-2z" fill="#e7f7ff" />
        <path d="M80 49h25m-22 5h19M7 63h107" stroke="#f9bc65" stroke-width="2" />
        <circle cx="57" cy="69" r="16" fill="#24304a" stroke="#a8b4b6" stroke-width="2" />
        <path
          v-for="i in 6"
          :key="i"
          :transform="'rotate(' + i * 30 + ' 57 69)'"
          d="M57 55v28"
          stroke="#c55642"
          stroke-width="3"
        />
        <path d="M22 74 57 69l24 5" stroke="#e8b971" stroke-width="3" />
        <circle cx="57" cy="69" r="4" fill="#fff1b9" />
      </g>
      <g v-else>
        <rect
          x="5"
          y="21"
          width="110"
          height="42"
          rx="4"
          :fill="paint"
          stroke="#192841"
          stroke-width="2"
        />
        <path d="M5 44h110v18H5z" fill="#122443" opacity=".32" />
        <path d="M6 28h108M5 59h110" stroke="#efbd72" stroke-width="2" />
        <path d="M2 23q1-11 10-11h96q9 0 10 11z" fill="#25364c" />
        <path d="M3 18q0-8 12-8h90q11 0 12 8l-39-2-5 3-14-3z" fill="#e4f4ff" />
        <g v-for="x in [11, 27, 81, 97]" :key="x">
          <rect
            :x="x"
            y="32"
            width="12"
            height="16"
            rx="2"
            :fill="id === 3 ? '#b6d7e2' : '#ffd779'"
            stroke="#22354a"
            stroke-width="2"
          />
          <path :d="'M' + (x + 2) + ' 34h7l-7 8z'" fill="white" opacity=".56" />
        </g>
        <path d="M44 26h32v35H44z" fill="#102941" stroke="#d89d61" />
        <g v-if="id === 0">
          <path d="M49 36h22v17H49z" fill="#eca757" />
          <path d="M60 36v17m-11-10h22" stroke="#fff1c5" stroke-width="3" />
        </g>
        <path
          v-else-if="id === 1"
          d="M54 34v20m-4-20v9h8v-9m9 20V34q-5 1-4 10h4"
          fill="none"
          stroke="#fff2c4"
          stroke-width="2.4"
          stroke-linecap="round"
        />
        <g v-else-if="id === 2">
          <rect x="48" y="36" width="24" height="17" rx="2" fill="#fff3d0" />
          <path d="m48 37 12 9 12-9" fill="none" stroke="#a93634" stroke-width="2" />
        </g>
        <path
          v-else
          d="M51 34v16h18V34m-18 10h18m-16 7v4m14-4v4"
          fill="none"
          stroke="#acc9de"
          stroke-width="3"
        />
      </g>
    </g>
    <g v-else-if="shape === 'bag'">
      <ellipse cx="60" cy="82" rx="37" ry="6" fill="#0b2441" opacity=".24" />
      <path
        d="M47 24 35 10q5-9 16-5 7-4 15 0 17-5 17 4l-9 15q19 11 22 42l5 12q-3 6-12 3-24 6-58 0-16 5-11-5l4-10q-1-29 23-42"
        :fill="id === 2 ? '#fffdfa' : '#f5d791'"
        stroke="#6e493e"
        stroke-width="2.5"
      />
      <path
        d="M46 28q-18 22-10 41l-15 11 5-20q4-27 20-32m26 0q20 23 9 41-17 14-49 10 34 7 57 0l10 1-6-17q-6-28-21-35M55 20l-7-13 10 6 1 7m10-1 7-11-4 13"
        fill="#b37648"
        opacity=".29"
      />
      <path
        d="M43 20 75 24M44 26l31-6q24-3 8 9l-8-5 9 15m-11-15 2 15"
        fill="none"
        :stroke="cord"
        stroke-width="4.5"
        stroke-linecap="round"
      />
      <g v-if="id !== 2">
        <circle
          cx="57"
          cy="55"
          r="18"
          fill="#fff2c9"
          stroke="#b28253"
          stroke-width="1.5"
          stroke-dasharray="3 2"
        />
        <path v-if="id !== 3" d="m57 40-8 12h4l-8 13h10v4h4v-4h10l-8-13h4z" fill="#286252" />
        <path
          v-else
          d="M44 50q3-5 7 0t7 0t7 0t6 0M44 57q3-5 7 0t7 0t7 0t6 0M47 64q3-5 7 0t7 0t7 0"
          fill="none"
          stroke="#296184"
          stroke-width="3"
        />
      </g>
    </g>
    <g v-else-if="shape === 'seal'" :stroke="ink" fill="none" transform="rotate(-9 60 45)">
      <circle cx="60" cy="45" r="40" stroke-width="3" />
      <circle cx="60" cy="45" r="35" stroke-dasharray="2 3" stroke-width="2" />
      <path d="M26 43h68M30 50h12m36 0h12" stroke-width="2" />
      <path
        v-if="id === 0 || id === 2"
        d="m60 13 4 9 11 1-8 7 2 10-9-6-9 6 2-10-8-7 11-1z"
        :fill="ink"
      />
      <path v-else d="M63 14a13 13 0 1 0 10 20 14 14 0 0 1-10-20" :fill="ink" />
      <text
        x="60"
        y="69"
        font-family="Georgia,serif"
        font-weight="bold"
        font-size="28"
        text-anchor="middle"
        :fill="ink"
        stroke="none"
      >
        {{ id === 0 || id === 3 ? '16' : '61' }}
      </text>
      <path d="M7 47h12m-15 6h15m82-15h15m-15 6h12" stroke-width="2" stroke-linecap="round" />
    </g>
    <g v-else-if="shape === 'meet'">
      <g v-if="id < 3">
        <circle cx="60" cy="45" r="41" fill="#283954" stroke="#e2ac61" stroke-width="3" />
        <circle cx="60" cy="45" r="35" :fill="lit ? '#ffe397' : '#fff4d6'" />
        <path
          v-for="tick in 12"
          :key="tick"
          d="M60 13v6"
          :transform="'rotate(' + tick * 30 + ' 60 45)'"
          stroke="#394259"
          :stroke-width="tick % 3 === 0 ? 3 : 1.5"
        />
        <path
          d="M60 45V25"
          :transform="'rotate(' + (180 + (id - 1) * 2.5) + ' 60 45)'"
          stroke="#233953"
          stroke-width="5"
          stroke-linecap="round"
        />
        <path
          d="M60 50V19"
          :transform="'rotate(' + (id - 1) * 30 + ' 60 45)'"
          stroke="#b63130"
          stroke-width="3"
          stroke-linecap="round"
        />
        <circle cx="60" cy="45" r="4" fill="#c7803b" />
      </g>
      <g v-else>
        <path
          d="M14 84V30a46 25 0 0 1 92 0v54H88V37H32v47z"
          fill="#b54e3c"
          stroke="#273853"
          stroke-width="3"
        />
        <path d="M9 32Q60-12 111 32v5H9z" fill="#314663" stroke="#1d2b46" stroke-width="2" />
        <path d="M9 31Q60-14 111 31l-12-1-3-4-4 1q-29-24-71 3z" fill="#f0f9ff" />
        <path d="M12 40h24M84 40h24M12 81h24m48 0h24" stroke="#6e3a34" stroke-width="6" />
        <path d="M23 47v21m74-21v21" :stroke="lit ? '#fff5b4' : '#ffc561'" stroke-width="6" />
        <rect
          x="42"
          y="22"
          width="36"
          height="33"
          rx="4"
          fill="#154052"
          stroke="#f9cb71"
          stroke-width="2"
        />
        <text
          x="60"
          y="47"
          font-size="23"
          font-family="Georgia,serif"
          font-weight="bold"
          fill="#fff6de"
          text-anchor="middle"
        >
          {{ id === 3 ? 'N' : 'S' }}
        </text>
      </g>
    </g>
    <g v-else-if="shape === 'house'">
      <path d="M3 80q43-10 114 0l-9 5-72 3z" fill="#cee9f4" />
      <path d="M76 14h10v29H76z" fill="#783d3c" />
      <path d="M74 14h14" stroke="#fff8e6" stroke-width="4" />
      <path
        :d="id === 0 ? 'M14 26h92v54H14z' : 'M22 49h76v31H22z'"
        :fill="['#b64739', '#a05a3d', '#a78656'][id]"
        stroke="#432f3e"
        stroke-width="2"
      />
      <path
        v-if="id === 0"
        d="M7 31 21 8h78l14 23z"
        fill="#364865"
        stroke="#192c4b"
        stroke-width="2"
      />
      <path v-if="id === 0" d="M6 28 19 6h81l14 22-22-5-16 3-4-4-20 1-34 4z" fill="#f2faff" />
      <path v-if="id === 0" d="M18 53h84" stroke="#ebae62" stroke-width="3" />
      <path v-else d="M13 51 60 17l48 34z" fill="#613d38" stroke="#372d41" stroke-width="2" />
      <path v-if="id !== 0" d="M10 50 60 13l51 37-28-10-7-6-4 1-12-9-29 18z" fill="#f2faff" />
      <rect v-if="id !== 2" x="51" y="58" width="18" height="22" fill="#44323d" />
      <path v-if="id === 0" d="M41 60 48 50h24l7 10z" fill="#e6b564" />
      <g
        v-for="x in id === 2 ? [33, 53] : [29, 79]"
        :key="x"
        :fill="lit ? '#fff6bc' : '#fabb5b'"
        stroke="#56363c"
        stroke-width="2"
      >
        <rect :x="x" y="58" width="12" height="15" />
        <rect v-if="id === 0" :x="x" y="34" width="12" height="14" />
        <path :d="'M' + (x + 6) + ' 58v15'" />
      </g>
      <g v-if="id === 2" fill="none" stroke="#442e39">
        <circle cx="89" cy="64" r="20" stroke-width="5" fill="#98744a" />
        <path
          v-for="i in 4"
          :key="i"
          d="M89 44v40"
          :transform="'rotate(' + i * 45 + ' 89 64)'"
          stroke-width="3"
        />
        <circle cx="89" cy="64" r="5" fill="#e3ae63" stroke-width="2" />
      </g>
    </g>
    <g v-else-if="shape === 'lamp'">
      <path d="M44 28V16a16 13 0 0 1 32 0v12" stroke="#2d3e57" stroke-width="5" fill="none" />
      <path
        d="M42 17h36l10 12v10H32V29zM34 69h52l6 13q-32 7-64 0z"
        fill="#274360"
        stroke="#172a46"
        stroke-width="2"
      />
      <rect
        x="35"
        y="33"
        width="50"
        height="39"
        rx="12"
        :fill="glass"
        stroke="#16283f"
        stroke-width="4"
      />
      <ellipse v-if="lit" cx="60" cy="53" rx="37" ry="35" :fill="glass" opacity=".32" />
      <ellipse
        cx="59"
        cy="53"
        :rx="lit ? 14 : 7"
        :ry="lit ? 16 : 11"
        fill="#fff"
        :opacity="lit ? 1 : 0.5"
      />
      <path d="M43 40v25m34-25v25" stroke="#35405a" stroke-width="3" />
      <path
        d="M35 30h50M38 73h44m-36-52h28"
        stroke="#e6b76b"
        stroke-width="4"
        stroke-linecap="round"
      />
    </g>
    <g v-else-if="shape === 'cart'">
      <path
        d="M10 16h14l10 48h78"
        fill="none"
        stroke="#212f48"
        stroke-width="6"
        stroke-linecap="round"
      />
      <path d="M31 59h79v8H31z" fill="#ad3838" />
      <circle
        v-for="x in [42, 98]"
        :key="x"
        :cx="x"
        cy="74"
        r="8"
        fill="#d49b61"
        stroke="#18223a"
        stroke-width="5"
      />
      <path d="M35 25h37v34H35z" fill="#d89448" stroke="#804334" stroke-width="2" />
      <path d="M54 26v32M36 42h35" stroke="#fee1a9" stroke-width="5" />
      <path d="M72 37h34v22H72z" fill="#f6db9c" stroke="#754136" stroke-width="2" />
      <path d="M89 38v20" stroke="#b43435" stroke-width="6" />
    </g>
    <g v-else-if="shape === 'van'">
      <path d="M8 69V44l10-5 14-21h77v51z" fill="#b73c3b" stroke="#462d3d" stroke-width="3" />
      <path d="M28 17h84l-7-5-73 1z" fill="#ebf9ff" />
      <path d="M31 23h15v17H21z" fill="#fac775" stroke="#263f5c" stroke-width="2" />
      <path d="M9 57h100" stroke="#ecaf5e" stroke-width="4" />
      <path d="M54 20v45" stroke="#85313d" stroke-width="2" />
      <path d="M65 28h32v21H65z" fill="#fff2cd" />
      <path d="m65 29 16 12 16-12" fill="none" stroke="#86333a" stroke-width="3" />
      <circle
        v-for="x in [28, 90]"
        :key="x"
        :cx="x"
        cy="68"
        r="11"
        fill="#a5b1c2"
        stroke="#1c2940"
        stroke-width="7"
      />
      <circle cx="9" cy="50" r="5" fill="#ffe98b" />
    </g>
    <g v-else>
      <rect
        x="8"
        y="12"
        width="104"
        height="66"
        rx="5"
        fill="#fff1cf"
        stroke="#ad7644"
        stroke-width="3"
      />
      <path d="M9 76 60 35l51 41" fill="#ffe4b1" stroke="#dcb383" stroke-width="2" />
      <path d="m9 16 51 39 51-39" fill="#fff7df" stroke="#c19357" stroke-width="3" />
      <circle cx="60" cy="50" r="11" fill="#b83234" stroke="#7c3432" stroke-width="2" />
      <path d="M60 43v14m-6-11 12 8m0-8-12 8" stroke="#fed694" stroke-width="2" />
    </g>
  </svg>
</template>
