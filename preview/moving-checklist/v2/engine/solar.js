// Solar position (NOAA equations). Hours are local clock time, US Eastern with daylight saving.
const R = Math.PI / 180;
export const SITE = { lat: 28.544, lon: -81.193, tz: -5 };

const dow = (y, m, d) => new Date(Date.UTC(y, m - 1, d)).getUTCDay();
export function isDST(y, m, d, hour = 12) {
  const start = 8 + (7 - dow(y, 3, 8)) % 7, end = 1 + (7 - dow(y, 11, 1)) % 7;   // 2nd Sunday of March, 1st Sunday of November
  if (m < 3 || m > 11) return false; if (m > 3 && m < 11) return true;
  return m === 3 ? d > start || (d === start && hour >= 2) : d < end || (d === end && hour < 2);
}
function terms(jd) {
  const T = (jd - 2451545) / 36525, L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360, M = 357.52911 + T * (35999.05029 - 0.0001537 * T), e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T);
  const C = Math.sin(M * R) * (1.914602 - T * (0.004817 + 0.000014 * T)) + Math.sin(2 * M * R) * (0.019993 - 0.000101 * T) + Math.sin(3 * M * R) * 0.000289;
  const om = 125.04 - 1934.136 * T, lam = L0 + C - 0.00569 - 0.00478 * Math.sin(om * R);
  const eps = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60 + 0.00256 * Math.cos(om * R);
  const decl = Math.asin(Math.sin(eps * R) * Math.sin(lam * R)), y = Math.tan(eps * R / 2) ** 2;
  const eot = 4 / R * (y * Math.sin(2 * L0 * R) - 2 * e * Math.sin(M * R) + 4 * e * y * Math.sin(M * R) * Math.cos(2 * L0 * R) - 0.5 * y * y * Math.sin(4 * L0 * R) - 1.25 * e * e * Math.sin(2 * M * R));
  return { decl, eot };
}
const jdOf = (y, m, d, utcH) => Date.UTC(y, m - 1, d) / 86400000 + 2440587.5 + utcH / 24;

/** @returns {{az:number, el:number, sunrise:number|null, sunset:number|null, noon:number, dst:boolean}} degrees, azimuth clockwise from north; clock hours */
export function solar({ month, day, hour, year = 2026 }, site = SITE) {
  const dst = isDST(year, month, day, hour), off = site.tz + (dst ? 1 : 0), utc = hour - off, { decl, eot } = terms(jdOf(year, month, day, utc));
  const tst = (((utc * 60 + eot + 4 * site.lon) % 1440) + 1440) % 1440, ha = (tst / 4 - 180) * R, la = site.lat * R;
  const sinEl = Math.sin(la) * Math.sin(decl) + Math.cos(la) * Math.cos(decl) * Math.cos(ha), geo = Math.asin(Math.max(-1, Math.min(1, sinEl)));
  const az = (Math.atan2(Math.sin(ha), Math.cos(ha) * Math.sin(la) - Math.tan(decl) * Math.cos(la)) / R + 180 + 360) % 360;
  const e = geo / R, te = Math.tan(geo), ref = e > 85 ? 0 : e > 5 ? 58.1 / te - 0.07 / te ** 3 + 0.000086 / te ** 5 : e > -0.575 ? 1735 + e * (-518.2 + e * (103.4 + e * (-12.79 + e * 0.711))) : -20.772 / te;
  const day0 = terms(jdOf(year, month, day, 12 - off)), noon = (720 - 4 * site.lon - day0.eot) / 60 + off;
  const edge = s => { let t = noon + s * 6; for (let i = 0; i < 4; i++) { const q = terms(jdOf(year, month, day, t - off)), c = (Math.cos(90.833 * R) - Math.sin(la) * Math.sin(q.decl)) / (Math.cos(la) * Math.cos(q.decl)); if (Math.abs(c) > 1) return null; t = (720 - 4 * site.lon - q.eot) / 60 + off + s * Math.acos(c) / R / 15; } return t; };
  return { az, el: e + ref / 3600, sunrise: edge(-1), sunset: edge(1), noon, dst };
}
/** Unit vector toward the sun in three.js space (x north, y up, z east). */
export const sunDir = (az, el) => [Math.cos(el * R) * Math.cos(az * R), Math.sin(el * R), Math.cos(el * R) * Math.sin(az * R)];
