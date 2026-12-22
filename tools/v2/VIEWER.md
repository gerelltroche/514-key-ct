# v2 viewer: engine and interface contract

Static site, no build step, ES modules, everything vendored in `app/v2/vendor/` (three 0.188 module builds plus only the addons used; meshopt decoder). No CDN, no external fonts: works offline. Must run from any sub-path (relative URLs only).

- `app/v2/engine/*.js` (Engine author). `import { createEngine } from './engine/engine.js'`
- `app/v2/index.html`, `app/v2/ui/*` (Interface author). Loads `../data.js` and `../data2.js` (window.HOUSE, read only), then the engine.

## Engine API
    const E = await createEngine(canvas, { house: HOUSE, base: './assets/', onProgress(f, label) })
    E.on(event, fn)            // 'ready' 'select' 'hover' 'room' 'mode' 'camera' 'measure' 'light' 'place'
    E.setMode('orbit'|'walk'|'plan')            E.mode
    E.goHome() E.view(name)    // 'front','rear','aerial','doll','roof','pool','chimney','street' and every view name used in HOUSE.systems
    E.goRoom(roomId, {fly:true})   // walk mode: standing at a well-composed spot in that room
    E.fitComponent(compId)  E.focusPoint([X,Y,h], radius)
    E.select(compId | null, {label})   E.selected
    E.setRoof(bool)  E.setCut(feet | null)      // dollhouse section height; cut walls get a solid cap colour
    E.setXray(bool)  E.setSystems(['plumb','drain','elec','hvac','fire','struct','poolp'])   // glowing routes from tools/v2/data/routes.json (copied to assets/routes.json)
    E.setLight({ preset:'day'|'gold'|'night'|'overcast', lamps:0..1 })   E.light
    E.setSunStudy({ month, day, hour } | null)  // real solar position for 28.544 N, 81.193 W, US Eastern with DST; live shadow-mapped sun over the baked sky layer. Returns {az, el, sunrise, sunset}
    E.setFurniture(bool)
    E.setFinish(slot, option | null)            // slot 'floor:<room>', 'walls:<room>' or 'walls' for all, 'counter','cab','roof','exterior'; option from HOUSE.swaps {id,color,tex}
    E.setStatus({compId: '#hex'} | null)        // heat map colouring
    E.setPins([{id, at:[X,Y,h] | comp:id, label, tone}], onClick)
    E.setMeasure(bool)         // tap two points: snaps to corners and edges, shows feet and inches, keeps a list; 'measure' event with the list
    E.placeBox({id,name,w,d,h,color,X,Y,rot}) E.removeBox(id)   // "will our sofa fit": drag on the floor, rotate, red when it hits a wall or cabinet; 'place' event {id,X,Y,rot,room,clear:{n,s,e,w},hit}
    E.toggleDoor(name)         // also on tap
    E.anchor(compId) -> [X,Y,h]   E.roomAt(X,Y) -> roomId    E.pose() / E.setPose(p)   // for share links
    E.snapshot({w,h}) -> Blob  E.setQuality('auto'|'high'|'low')   E.stats()
Plan coordinates everywhere: X north, Y west, h up, feet. three.js space is (X, h, -Y).
