// makes small boards for the tests
let k = 0; const id = () => `00000000-0000-0000-0000-${String(++k).padStart(12, '0')}`;
export const pad = (n, x, y, net, w = 0.6, h = 0.6) => ({ n, x, y, net, w, h });
export function board(size, parts, extra = '', layers = ['F.Cu', 'B.Cu']) {
  const [W, H] = size, fp = parts.map(p => `(footprint "t:${p.ref}" (layer "F.Cu") (uuid "${id()}") (at ${p.x} ${p.y}) (property "Reference" "${p.ref}" (at 0 -3) (layer "F.SilkS") (uuid "${id()}") (effects (font (size 1 1) (thickness 0.15)))) (attr smd)\n${p.pads.map(q => `(pad "${q.n}" smd rect (at ${q.x} ${q.y}) (size ${q.w} ${q.h}) (layers "F.Cu" "F.Mask") (net "${q.net}") (uuid "${id()}"))`).join('\n')})`).join('\n');
  return `(kicad_pcb (version 20250901) (generator "test") (general (thickness 1.6)) (paper "A4") (layers ${layers.map((l, i) => `(${l === 'B.Cu' ? 2 : i ? 2 + 2 * i : 0} "${l}" signal)`).join(' ')} (25 "Edge.Cuts" user))\n(setup (pad_to_mask_clearance 0))\n${fp}\n(gr_rect (start 0 0) (end ${W} ${H}) (stroke (width 0.05) (type default)) (fill no) (layer "Edge.Cuts") (uuid "${id()}"))\n${extra}\n)`;
}
export const gndZone = (W, H, layer) => `(zone (net "GND") (layer "${layer}") (uuid "${id()}") (hatch edge 0.5) (connect_pads (clearance 0.2)) (min_thickness 0.2) (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.3)) (polygon (pts (xy 0.5 0.5) (xy ${W - 0.5} 0.5) (xy ${W - 0.5} ${H - 0.5}) (xy 0.5 ${H - 0.5}))))`;
export const track = (net, a, b, w = 0.25, layer = 'F.Cu') => `(segment (start ${a}) (end ${b}) (width ${w}) (layer "${layer}") (net "${net}") (uuid "${id()}"))`;
