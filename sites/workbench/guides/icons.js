const paths = {
  side: 'M4 4h16v16H4z M10 4v16',
  info: 'M12 21a9 9 0 1 1 0-18 9 9 0 0 1 0 18M12 11v5M12 7.5v.4',
  play: 'M6 4l13 8-13 8z',
  pause: 'M7 5v14m10-14v14',
  target:
    'M12 20a8 8 0 1 1 0-16 8 8 0 0 1 0 16M12 14a2 2 0 1 1 0-4 2 2 0 1 1 0 4M2 12h4m12 0h4M12 2v4m0 12v4',
  orbit: 'M21 10c3 3-2 8-10 8S0 13 4 10m8 11c-4 0-7-5-5-12S14 0 17 6s1 11-2 13M20 7v5h-5',
  expand: 'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
  plus: 'M4 12h16M12 4v16',
  minus: 'M4 12h16',
  reset: 'M4 5v6h6M4 11a8 8 0 1 1 1 6',
  cycle: 'M4 9a6 6 0 0 1 6-5h9l-3-3m3 3-3 3M20 15a6 6 0 0 1-6 5H5l3 3m-3-3 3-3',
  close: 'M6 6l12 12M6 18 18 6',
  layers: 'M2 8l10-5 10 5-10 5zM2 13l10 5 10-5M3 17l9 5 9-5',
  move: 'M5 7l4-4 8 8-5 5zM12 16l5-5 3 3-5 5zM3 20h8m-8 0 2-2m-2 2 2 2',
  tilt: 'M5 18l4-13h5l4 13zM2 6Q11-1 21 6m-4 0h4V2M3 21h17',
  rotate: 'M20 10a8 8 0 1 0-1 7M20 4v6h-6M12 8v8',
  prev: 'M15 5l-7 7 7 7',
  next: 'M9 5l7 7-7 7',
  breast: 'M4 3v5c0 4 3 10 8 10s8-6 8-10V3M5 20q7-3 14 0M12 10v1',
  carotid: 'M6 22V12L3 3m7 19V12L7 3m3 11 8-11M10 20 22 4',
  thyroid: 'M12 10C1-2 2 6 4 15c1 6 5 6 8 1 3 5 7 5 8-1 2-9 3-17-8-5ZM12 3v4',
  pregnancy:
    'M9 3c-2 4-5 6-5 11a8 8 0 0 0 16 0c0-4-5-5-5-10M13 11a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 16q7 6 9-2l-4 2',
  abdomen: 'M6 2C8 9 2 13 5 22M18 2c-2 7 4 11 1 20M6 9q6-3 12 0M5 16q7 4 14 0M12 13v1',
  heart:
    'M10 7C6 4 2 8 4 13c2 5 9 8 14 8 3-5 3-13-2-14l1-4h-3l-1 4m-3 0L9 3H6l1 4m5 2c-2 2-3 6-1 9m-1-5c3 0 4 2 6 3',
  check: 'M4 13l5 5 11-12',
  compass: 'M12 21a9 9 0 1 1 0-18 9 9 0 0 1 0 18M16 8l-3 5-5 3 3-5z',
}
export function icon(name) {
  return '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="' + paths[name] + '"/></svg>'
}
