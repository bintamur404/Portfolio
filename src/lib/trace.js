// One heartbeat as an electrocardiogram draws it. x runs from -0.5 to 0.5 around the spike, the result from about -0.2 to 1.
const bump = (x, at, wide, high) => high * Math.exp(-(((x - at) / wide) ** 2))
const beat = (x) => bump(x, -0.17, 0.028, 0.11) + bump(x, -0.034, 0.009, -0.1) + bump(x, 0, 0.0095, 1) + bump(x, 0.03, 0.011, -0.24) + bump(x, 0.2, 0.052, 0.19)

/** Where to look at it: close together where the line bends. */
const run = (from, to, step) => Array.from({ length: Math.round((to - from) / step) }, (_, i) => +(from + i * step).toFixed(4))
const STEPS = [...run(-0.26, -0.08, 0.015), ...run(-0.065, 0.075, 0.005), ...run(0.075, 0.34, 0.0177), 0.34]
const line = (points) => points.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join('L')

/** The beat above an entry, in a box of 100 by 100. The line runs on to both sides at the same height, so that beats side by side join up. */
export const ACROSS = `M-40 78L${line(STEPS.map((x) => [30 + x * 118, 78 - beat(x) * 74]))}L140 78`
/** The same beat turned on its side, for the list on a phone, in pixels. The line runs on further than any entry is long. */
export const DOWN = `M8 0L${line(STEPS.map((x) => [8 + beat(x) * 26, 33 + x * 120]))}L8 3000`
