<script setup lang="ts">
defineOptions({ name: 'MuseumArtifact' })
import { computed } from 'vue'
import { seasons } from './exhibits'

const props = withDefaults(
  defineProps<{
    kind: string
    season?: number
    marked?: boolean
    active?: boolean
    advanced?: boolean
    inspection?: boolean
  }>(),
  { season: 0 }
)
const photo = computed(() => /^(rabbit|star)/.test(props.kind))
const crate = computed(() =>
  ['spring', 'summer', 'autumn', 'winter', 'packing', 'lid'].includes(props.kind)
)
const tint = computed(() => seasons[props.season] ?? '#c6754b')
</script>

<template>
  <svg
    viewBox="0 0 120 80"
    class="mm-relic"
    :class="{ 'mm-active': active }"
    aria-hidden="true"
    fill="none"
    stroke-linejoin="round"
    stroke-linecap="round"
  >
    <g v-if="photo">
      <rect x="4" y="1" width="112" height="78" rx="1" fill="#ffebc3" />
      <rect x="9" y="6" width="102" height="65" fill="#b88056" />
      <path d="M9 56L19 46L37 48L64 35L80 45L95 39L111 50V71H9Z" fill="#94603c" />
      <path d="M17 56V13H103V56" stroke="#ecc494" stroke-width="2" />
      <path d="M12 7H108V17C90 27 69 18 60 15C52 20 28 26 12 17Z" fill="#603d33" />
      <path d="M9 7H31Q33 27 18 34L27 66H9ZM111 7H89Q87 27 102 34L93 66H111Z" fill="#795040" />
      <path d="M14 8Q27 22 16 30M106 8Q93 22 104 30" stroke="#dfb47d" stroke-width="2" />
      <circle cx="60" cy="31" r="14" fill="#9e6b48" />
      <circle cx="60" cy="31" r="12.5" fill="#e8c896" />
      <g v-if="kind.endsWith('Clock')" stroke="#51342e">
        <circle cx="60" cy="31" r="12" stroke-width="2.5" />
        <path d="M60 22V24 M51 31H53 M67 31H69 M60 38V40 M54 27L60 31L64 24" stroke-width="2" />
      </g>
      <g v-else>
        <circle cx="60" cy="31" r="14.5" fill="#b88056" />
        <path d="M49 34H71M52 38H68" stroke="#dba876" />
      </g>
      <g
        v-for="(x, i) in [24, 40, 60, 82, 96]"
        :key="x"
        :transform="'translate(' + x + ' ' + (i % 2 ? 57 : 61) + ')'"
        fill="#402c2b"
      >
        <circle cy="-2" r="5" />
        <path d="M-8 9Q-5 -2 0 2Q6 -1 9 9V10H-8Z" />
      </g>
      <path d="M36 61L43 43M79 61L82 40" stroke="#f9dba3" stroke-width="2" />
      <g
        v-for="x in [43, 82]"
        :key="x"
        :transform="'translate(' + x + ' ' + (x === 43 ? 40 : 36) + ')'"
        fill="#fff0c0"
        stroke="#573833"
        stroke-width="1.2"
      >
        <path
          v-if="kind.startsWith('rabbit')"
          d="M-6 0C-8 -1 -10 -13 -6 -13Q-4 -13 -2 -6Q0 -7 1 -6C2 -14 7 -18 8 -13Q9 -9 5 -3Q11 5 2 7Q-9 7 -6 0Z"
        />
        <path v-else d="M0 -10L3 -3L11 -3L5 2L7 10L0 5L-7 10L-5 2L-11 -3L-3 -3Z" />
      </g>
      <path
        d="M13 13L103 68M95 8L104 47M14 53L46 68"
        stroke="#f6d791"
        opacity=".25"
        stroke-width=".6"
      />
      <g fill="#ffedca" opacity=".65">
        <circle
          v-for="j in 22"
          :key="j"
          :cx="10 + ((j * 23) % 99)"
          :cy="9 + ((j * 43) % 59)"
          r=".55"
        />
      </g>
    </g>
    <g v-else-if="kind === 'moon' || kind === 'glass' || kind === 'rim'">
      <circle cx="60" cy="39" r="33" fill="#8697ab" opacity=".32" />
      <circle cx="60" cy="39" r="29" fill="#f6cc7b" stroke="#845440" stroke-width="3" />
      <circle cx="60" cy="39" r="25" fill="#fdf0bb" />
      <path d="M65 15Q47 17 40 32Q38 27 44 21Q54 13 65 15Z" fill="#fff9dc" />
      <path d="M76 20A25 25 0 0 1 43 57Q75 64 76 20" fill="#dc9e53" />
      <g fill="#eec780">
        <circle cx="50" cy="42" r="6" />
        <circle cx="44" cy="34" r="3" />
        <circle cx="61" cy="24" r="4" />
        <circle cx="66" cy="49" r="2" />
      </g>
      <g v-if="kind === 'rim' || (advanced && inspection)">
        <circle cx="60" cy="39" r="28" stroke="#bad4d7" stroke-width="4" />
        <circle cx="60" cy="39" r="28" stroke="#566985" stroke-width="2" stroke-dasharray="1 14" />
      </g>
      <path
        v-if="kind === 'glass'"
        d="M55 15L50 30L61 37L52 48L62 63M61 37L71 34L77 23M55 27L62 26"
        stroke="#8c5942"
        stroke-width="2.2"
      />
      <path
        d="M24 14L26 21L33 23L26 25L24 32L22 25L15 23L22 21ZM95 47L97 54L104 56L97 58L95 65L93 58L86 56L93 54Z"
        fill="#d99839"
      />
    </g>
    <g v-else-if="kind === 'boat' || kind === 'patch'" class="mm-boat">
      <path d="M7 45Q60 59 113 40L98 63H24Z" stroke="#502e25" stroke-width="3" fill="#a75030" />
      <path d="M13 49Q60 61 106 45L98 56Q58 67 23 58Z" fill="#e09749" />
      <path d="M18 52Q63 65 104 49M11 45L3 39M111 41L115 35" stroke="#ffe087" stroke-width="2.5" />
      <path d="M65 5V51M90 21L59 17M90 41L66 46" stroke="#62392e" stroke-width="3" />
      <path d="M64 7L47 10L58 15L65 14Z" fill="#c54138" />
      <path
        d="M62 14Q55 25 27 41L61 42ZM69 15Q77 20 92 38L69 42Z"
        fill="#f6d09b"
        stroke="#8e4935"
        stroke-width="2"
      />
      <path
        d="M56 23L61 24M45 32L60 34M70 22L78 24M69 31L85 32"
        stroke="#c77846"
        stroke-width="1.6"
      />
      <g
        v-if="kind === 'patch' || inspection"
        :transform="advanced && kind === 'patch' ? 'translate(80 55)' : 'translate(39 55)'"
      >
        <rect
          x="-9"
          y="-6"
          width="18"
          height="12"
          rx="1.5"
          fill="#e1ebed"
          stroke="#4d6976"
          stroke-width="1.5"
        />
        <path d="M-6 -3H6V3H-6Z" stroke="#687d8c" stroke-dasharray="1 5" stroke-width="1.6" />
      </g>
      <path d="M13 68H107M27 73H60M68 73H83" stroke="#66b8b9" stroke-width="2.2" />
    </g>
    <g v-else-if="kind === 'bridge' || kind === 'thread'">
      <path
        d="M6 52Q60 8 114 52V63H93Q62 12 27 63H6Z"
        fill="#ffc886"
        stroke="#6f382e"
        stroke-width="2.5"
      />
      <path
        d="M9 48Q60 6 111 48M9 34Q60 -8 111 34M9 33V48M25 24V36M42 17V29M60 15V27M78 17V29M95 24V36M111 33V48"
        stroke="#a84b3d"
        stroke-width="3"
      />
      <path d="M7 53Q60 11 113 53" stroke="#8f4c40" stroke-width="2" />
      <path d="M12 66H107M21 71H74M84 71H97M35 62H82" stroke="#62a4b3" stroke-width="2" />
      <g v-if="kind === 'thread' || (inspection && !advanced)" stroke="#b91f38" stroke-width="2.5">
        <path d="M50 30L52 40M58 29L60 39M66 29L68 39" />
        <path
          v-if="kind === 'thread'"
          d="M49 30L51 29M51 40H53M57 29H59M59 39H61M65 29H67M67 39H69"
          stroke="#4b2a24"
        />
      </g>
      <path
        v-if="inspection && advanced"
        d="M15 56Q21 33 20 53Q29 41 23 54L30 47"
        stroke="#453250"
        stroke-width="2"
      />
    </g>
    <g v-else-if="kind === 'cloud'" stroke="#46617d" stroke-width="2.5">
      <path
        d="M25 58C-5 51 9 24 27 33C23 9 62 3 68 26Q84 22 87 37C116 19 126 64 90 58Z"
        fill="#bbe1eb"
      />
      <path d="M14 45Q16 39 24 41C30 14 51 22 55 29Q31 29 29 46Z" fill="#efffff" stroke="none" />
      <path d="M38 51H76Q93 51 83 43Q79 40 75 45M18 64H70M44 69H89" />
    </g>
    <g v-else-if="kind === 'drape'">
      <path
        d="M14 9H106V68Q79 63 76 72L87 39Q64 38 60 18Q54 37 33 39L45 72Q32 64 14 69Z"
        fill="#ab3850"
        stroke="#53243d"
        stroke-width="3"
      />
      <path
        d="M19 11Q24 32 31 39L23 68M32 11Q36 25 43 32M101 11Q96 32 89 39L97 68M88 11Q84 25 77 32"
        stroke="#69243c"
        stroke-width="4"
      />
      <path d="M10 8H110M14 42L32 38M106 42L88 38" stroke="#de9e45" stroke-width="5" />
      <rect
        x="72"
        y="15"
        width="16"
        height="14"
        transform="rotate(14 80 22)"
        fill="#ae7881"
        stroke="#f9dfab"
        stroke-width="2"
        stroke-dasharray="3 3"
      />
    </g>
    <g v-else-if="kind === 'darkroom'">
      <rect
        x="14"
        y="15"
        width="92"
        height="57"
        rx="8"
        fill="#232941"
        stroke="#ae714b"
        stroke-width="3"
      />
      <path d="M14 28H106V20Q106 15 99 15H73L67 7H45L39 15H22Q14 15 14 22Z" fill="#cc8547" />
      <path d="M23 10H34V15H23ZM20 30H99V34H20Z" fill="#8d4f43" />
      <circle cx="60" cy="44" r="25" fill="#c88d51" stroke="#5a3d42" stroke-width="2" />
      <circle cx="60" cy="44" r="19" fill="#1d2e4a" stroke="#e9c38f" stroke-width="2" />
      <circle cx="60" cy="44" r="13" fill="#714565" />
      <circle cx="65" cy="39" r="5" fill="#fff7dd" />
      <circle cx="25" cy="40" r="4" fill="#e64b45" />
      <rect x="82" y="19" width="15" height="5" fill="#f5ddb9" />
    </g>
    <g v-else-if="kind === 'repair'">
      <path d="M31 14L89 64M85 12L31 64" stroke="#754637" stroke-width="11" />
      <path d="M33 14L89 61M85 12L31 62" stroke="#d68848" stroke-width="6" />
      <path d="M60 26L73 38M36 41L53 58" stroke="#90c9ce" stroke-width="4" />
      <path
        d="M35 16Q31 27 20 34Q2 14 24 6L35 4Z"
        fill="#384767"
        stroke="#272944"
        stroke-width="2"
      />
      <path
        d="M78 10L95 3L103 12L88 28Q68 28 78 10Z"
        fill="#87b9b3"
        stroke="#204d52"
        stroke-width="2"
      />
      <circle cx="61" cy="43" r="10" fill="#ffdd92" stroke="#925841" stroke-width="2" />
      <path d="M56 43H66M61 38V48" stroke="#724339" stroke-width="3" />
    </g>
    <g v-else-if="kind === 'class'">
      <path d="M18 70H102M37 50L29 70M83 50L91 70" stroke="#814934" stroke-width="5" />
      <rect
        x="11"
        y="6"
        width="98"
        height="52"
        rx="3"
        fill="#265358"
        stroke="#b17641"
        stroke-width="6"
      />
      <path
        d="M25 42Q43 23 63 42H25ZM44 43V23M31 32Q45 16 59 32M75 39Q87 38 91 26M86 14Q69 28 91 28Q74 36 74 19Z"
        stroke="#ede1ba"
        stroke-width="2"
      />
      <rect x="63" y="50" width="17" height="3" fill="#fbe8bc" />
    </g>
    <g v-else-if="crate">
      <path d="M18 25L28 10H92L102 25V68H18Z" fill="#bb7544" stroke="#623937" stroke-width="2.5" />
      <path d="M25 25H95V62H25Z" fill="#9e5b38" />
      <path d="M19 25H101M20 35H100M20 45H100M20 55H100" stroke="#70422d" stroke-width="1.8" />
      <path d="M21 26L95 63M99 26L24 63" stroke="#d08950" stroke-width="6" />
      <path
        d="M18 23H101V28H18ZM18 62H101V68H18Z"
        fill="#f6b468"
        stroke="#905031"
        stroke-width="1.5"
      />
      <path d="M33 11L27 24V68M88 11L93 24V68" stroke="#61494c" stroke-width="5" />
      <path d="M27 29V61M93 29V61" stroke="#c29e68" stroke-dasharray="1 8" stroke-width="2" />
      <g
        v-if="kind === 'lid' || kind === 'packing'"
        :transform="kind === 'lid' ? 'rotate(-9 60 13) translate(0 -7)' : ''"
      >
        <path d="M14 19L25 7H95L106 19V25H14Z" fill="#e5a55b" stroke="#773e2e" stroke-width="2" />
        <path d="M15 19H105" stroke="#773e2e" stroke-width="2" />
      </g>
      <rect
        x="43"
        y="32"
        width="34"
        height="24"
        fill="#ffebbb"
        stroke="#58373a"
        stroke-width="1.6"
        transform="rotate(-5 60 44)"
      />
      <g v-if="kind === 'packing'" stroke="#734132" stroke-width="2.7">
        <path d="M52 49V39M49 42L52 39L55 42M66 48V38M63 41L66 38L69 41" />
      </g>
      <g v-else :fill="tint" :stroke="tint">
        <g v-if="season === 0">
          <ellipse
            v-for="n in 5"
            :key="n"
            cx="60"
            cy="38"
            rx="3.2"
            ry="4.3"
            :transform="'rotate(' + 72 * n + ' 60 44)'"
          />
          <circle cx="60" cy="44" r="3" fill="#fde58e" stroke="none" />
        </g>
        <g v-if="season === 1">
          <circle cx="60" cy="44" r="5" />
          <path d="M60 34V54M50 44H70M53 37L67 51M53 51L67 37" stroke-width="2" />
        </g>
        <path v-if="season === 2" d="M49 50Q53 34 70 35Q67 54 52 49L48 53Z" />
        <path
          v-if="season === 3"
          d="M60 34V54M51 39L69 49M51 49L69 39M56 36L60 39L64 36M56 52L60 49L64 52M50 43L55 42L54 37M70 45L65 46L66 51"
          stroke-width="2"
          fill="none"
        />
      </g>
      <path
        v-if="marked"
        d="M84 24V55L92 49L100 55V24Z"
        fill="#ffe088"
        stroke="#a26038"
        stroke-width="1.5"
      />
    </g>
    <g v-else-if="kind === 'ledger'">
      <path
        d="M12 14Q34 8 60 17Q76 9 108 12V69Q78 66 60 74Q29 65 12 70Z"
        fill="#773937"
        stroke="#391f2e"
        stroke-width="3"
      />
      <path
        d="M16 10Q35 4 60 13Q83 3 103 9V63Q75 59 60 69Q34 59 16 63Z"
        fill="#ffe0a8"
        stroke="#966748"
        stroke-width="2"
      />
      <path
        d="M60 14V66M23 19L49 21M23 53L51 55M69 18L97 15M70 55L97 52"
        stroke="#986246"
        stroke-width="2"
      />
      <path
        d="M29 44L42 44Q58 44 62 28H91M81 21L91 28L81 35M29 28L42 28Q58 28 62 44H91M81 37L91 44L81 51"
        stroke="#b55c37"
        stroke-width="3"
      />
      <circle cx="36" cy="49" r="8" :fill="tint" stroke="#fff3c9" stroke-width="2" />
    </g>
    <g v-else-if="kind === 'bell'" class="mm-bell">
      <circle cx="60" cy="13" r="8" stroke="#996025" stroke-width="5" />
      <circle cx="60" cy="64" r="8" fill="#f9bc44" stroke="#693b2b" stroke-width="3" />
      <path
        d="M26 57C43 46 29 15 60 15S77 43 94 57Q61 64 26 57Z"
        fill="#db8e31"
        stroke="#693b2b"
        stroke-width="3"
      />
      <path d="M39 52C49 36 38 24 57 20Q48 40 50 52Z" fill="#ffdc83" />
      <path
        d="M26 57Q61 60 94 57L95 62Q61 67 25 62Z"
        fill="#ffcf67"
        stroke="#693b2b"
        stroke-width="3"
      />
      <path
        d="M31 43Q23 36 31 28M89 43Q97 36 89 28M21 49Q8 36 21 23M99 49Q112 36 99 23"
        stroke="#ffbf52"
        stroke-width="3"
      />
    </g>
    <g v-else-if="kind === 'bird'" class="mm-bird">
      <path
        d="M65 40Q30 30 17 60L37 53L32 66Q66 66 76 42Z"
        fill="#ce8142"
        stroke="#763245"
        stroke-width="2"
      />
      <path
        d="M15 32L44 34Q76 33 77 21Q85 11 91 22L104 22L93 29Q84 54 49 50Z"
        fill="#81c2c6"
        stroke="#28546b"
        stroke-width="2.5"
      />
      <path
        d="M72 36Q45 39 21 6L41 13L38 4L62 19Q69 23 72 36Z"
        fill="#dba65f"
        stroke="#a25b35"
        stroke-width="2.5"
      />
      <circle cx="86" cy="23" r="2" fill="#20213d" />
    </g>
  </svg>
</template>

<style scoped>
.mm-relic {
  display: block;
  pointer-events: none;
}
@media (prefers-reduced-motion: no-preference) {
  .mm-active .mm-boat {
    animation: mm-boat-rock 2.5s ease-in-out infinite alternate;
    transform-origin: 60px 48px;
  }
  .mm-active .mm-bell {
    animation: mm-bell-sound 0.56s ease-in-out 2 alternate;
    transform-origin: 60px 12px;
  }
  .mm-active .mm-bird {
    animation: mm-bird-flight 1.4s ease-in-out infinite alternate;
  }
}
@keyframes mm-boat-rock {
  to {
    transform: rotate(3deg) translateY(2px);
  }
}
@keyframes mm-bell-sound {
  0%,
  100% {
    transform: rotate(0);
  }
  30% {
    transform: rotate(14deg);
  }
  70% {
    transform: rotate(-13deg);
  }
}
@keyframes mm-bird-flight {
  to {
    transform: translate(3px, -3px);
  }
}
</style>
