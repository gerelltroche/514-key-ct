// 514 Key Ct house data. Plan coordinates in feet:
// X = feet north of the inside face of the south (garage-side) wall
// Y = feet west (toward the pool) of the inside face of the living-room front wall
// Layout is scaled from the listing's 3D tour and stated room sizes (about +/-1 ft). Not a survey.
window.HOUSE = (function () {
  const TODAY = '2026-12';

  // Exterior envelope, inside face of block walls (X,Y), clockwise from the garage front corner.
  // Exterior envelope, inside face of block walls (X,Y). Traced from the listing tour's top-down scan at 16.1 px per ft;
  // it agrees with the county sketch within about half a foot.
  const envelope = [[0,-2],[19.9,-2],[19.9,1.2],[32.1,1.2],[32.1,5],[39.2,5],[39.2,0],[55.7,0],[55.7,24.2],
    [59,24.2],[59,50.9],[50.1,50.9],[50.1,46.3],[46.3,46.3],[44.5,48.3],[44.5,51.9],[38.7,51.9],[37.3,49.7],[37.3,46.3],[0,46.3]];

  // Rooms: id, name, x0,x1,y0,y1, floor finish, ceiling height, notes
  const rooms = [
    ['garage','Garage (2 car)',0,19.7,-2,17.3,'concrete',9,'Not in the listing tour. County record: 420 sq ft, set 2 ft forward of the house front. Equipment positions come from your video.'],
    ['garage2','Garage alcove',13.3,19.7,17.3,20.9,'concrete',9,'Recess at the back of the garage with the water heater and the door to the laundry. Inferred from your video and the gap in the scan.'],
    ['closet3','Bedroom 3 closet (inferred)',0.1,13,17.7,20.9,'carpet',8,'Not scanned. Bifold closet doors seen in your video.'],
    ['dining','Dining room',20.1,31.8,1.2,12.4,'carpet',11,'Listing size 11.6 x 11.7. Vaulted. Arched front window.'],
    ['foyer','Foyer',32.4,39.3,5,12.4,'tile',12.5,'Double front doors with oval glass, recessed under the portico.'],
    ['foyer2','Foyer, Bedroom 2 side',36.9,42,12.4,18.3,'tile',12.5,'Tile continues to the Bedroom 2 double doors, which sit on a 45 degree wall.'],
    ['living','Living room',39.4,55.7,0,12.4,'carpet',11,'Listing size 16.6 x 12.9. Vaulted. Arched front window with sidelights. The corner by the foyer is clipped at 45 degrees in reality.'],
    ['kitchen','Kitchen and nook',20.1,32.2,13.4,29,'tile',12.5,'Listing size 16.7 x 16.8. Pantry, refrigerator and range on the south wall. The counter wraps the family room side with the sink, turns 45 degrees and returns along the gallery, with a raised bar on the outside.'],
    ['gallery','Gallery (central hall)',32.2,36.9,12.4,29.2,'tile',12.5,'Straight sight line from the front doors to the pool sliders.'],
    ['hallcl','Hall closet (not scanned)',37.3,42,18.3,24.4,'tile',8,'Closet doors on the gallery wall. Interior not seen.'],
    ['bed2','Bedroom 2',42,55.4,13.4,23.9,'carpet',8,'Listing size 15.1 x 10.11 including the angled entry.'],
    ['bath3','Bath 3',38.1,47.3,24.8,29.2,'tile',8,'Hall bath. Vanity, toilet, then tub and shower at the far end.'],
    ['family','Family room',20.1,36.9,29.2,46.3,'tile',12.5,'Listing size 16.7 x 16.7. Vaulted with three skylights. Pocket sliders to the lanai.'],
    ['primary','Primary bedroom',38.1,52.3,30.2,46.3,'carpet',9.5,'Listing size 15.4 x 21.11 including the bay. Tray ceiling. See-through fireplace on the family room wall.'],
    ['bay','Primary bay',38.7,44.5,46.3,51.9,'carpet',8.5,'Rear bay: a wide window facing the pool, a narrow window on the angled south corner and a side window on the north.'],
    ['tubbathA','Primary tub bath',53.5,59,24.5,30.2,'tile',8,'Corner garden tub under the glass block window.'],
    ['tubbathB','Primary tub bath (vanity side)',52.8,59,30.2,34.5,'tile',8,'Vanity along the north wall. Entry from the bedroom at an angle in reality.'],
    ['showerB','Primary shower bath entry',52.8,59,44,46.4,'tile',8,'Angled door from the bedroom opens into this corner of the shower bath.'],
    ['wic','Primary walk-in closet',52.8,59,34.9,44,'carpet',8,'Wire shelving. An access panel sits high on the end wall.'],
    ['showerA','Primary shower bath',50.1,59,46.4,50.9,'tile',8,'Vanity, walk-in shower with two obscure windows at the corner, and a toilet with an exterior door to the lanai. Fixture positions are approximate.'],
    ['laundry','Laundry',13.3,19.7,21.3,29,'tile',8,'Listing size 6.4 x 7.6. Washer and dryer on the north side, utility sink. Door to the garage.'],
    ['hall','South wing hall',13.3,20.1,29.2,32.6,'tile',8,'Large ceiling return-air grille here.'],
    ['hall2','South wing vestibule',11.3,16.9,32.6,35.1,'tile',8,'Bedroom 4 and Bath 4 open off this vestibule through doors on 45 degree walls. A third, plain 45 degree wall runs from beside the Bedroom 3 door to the Bedroom 4 door (seen in the hall frame of your video).'],
    ['bed3','Bedroom 3',0.1,13,21.3,32.3,'carpet',8,'Listing size 12.7 x 11.1.'],
    ['closets','Bedroom 4 closet',0.1,11.3,32.6,34.8,'carpet',8,'Not scanned. Closet doors seen beside the bedroom door in your video. Its east end is drawn running to the back of the angled vestibule wall; what is really behind that wall is a guess.'],
    ['bed4','Bedroom 4',0.1,13.8,35,46.3,'carpet',8,'Listing size 13.4 x 11.1.'],
    ['bath4','Bath 4 (pool bath)',14,19.4,35.1,46.3,'tile',8,'Vanity and toilet on one side, tub and shower at the rear, exterior door with frosted glass to the lanai.']
  ];

  // Wall openings. d:'X' = wall runs along X at Y=c;  d:'Y' = wall runs along Y at X=c.  a..b along the wall, h0..h1 height.
  const cuts = [
    {d:'X',c:-2,a:1.9,b:17.9,h0:0,h1:7,k:'gdoor',n:'Garage door'},
    {d:'X',c:1.2,a:24,b:28,h0:2,h1:8.8,k:'win',arch:6.7,out:-1,n:'Dining window with half-round top'},
    {d:'X',c:5,a:33.4,b:38.3,h0:0,h1:9,k:'entry',arch:6.9,out:-1,n:'Front doors with oval glass and half-round transom'},
    {d:'X',c:0,a:43.4,b:51.8,h0:2,h1:9.2,k:'win',arch:7,out:-1,n:'Living room windows with arched top'},
    {d:'X',c:17.3,a:13.5,b:19.6,h0:0,h1:8.8,k:'open'},
    {d:'Y',c:32.1,a:5.2,b:12.4,h0:0,h1:11,k:'open'},
    {d:'Y',c:39.35,a:5.2,b:12.4,h0:0,h1:11,k:'open'},
    {d:'X',c:12.4,a:32.4,b:43.5,h0:0,h1:11,k:'open'},
    {d:'Y',c:36.9,a:12.5,b:18.1,h0:0,h1:11,k:'open'},
    {d:'X',c:12.9,a:22.6,b:25.3,h0:0,h1:7.5,k:'open'},
    {d:'Y',c:32.2,a:18.6,b:29.4,h0:0,h1:12.6,k:'open'},
    {d:'X',c:29.1,a:20.3,b:36.8,h0:0,h1:12.6,k:'open'},
    {d:'Y',c:42,a:12.4,b:19.5,h0:0,h1:8,k:'open'},
    {d:'X',c:18.3,a:40.9,b:42.2,h0:0,h1:8,k:'open'},
    {d:'X',c:13.4,a:41.8,b:43.7,h0:0,h1:8,k:'open'},
    {d:'Y',c:37.1,a:18.9,b:21.3,h0:0,h1:6.8,k:'sdoor',n:'Hall closet door'},
    {d:'Y',c:37.1,a:21.9,b:24.2,h0:0,h1:6.8,k:'sdoor',n:'Second hall closet door'},
    {d:'Y',c:37.5,a:25.6,b:28.2,h0:0,h1:6.8,k:'door',n:'Bath 3 door'},
    {d:'Y',c:37.5,a:32.6,b:35.4,h0:0,h1:6.8,k:'door',n:'Primary bedroom door'},
    {d:'Y',c:37.5,a:37.2,b:41.6,h0:0.35,h1:3.1,k:'fire'},
    {d:'X',c:46.3,a:24.3,b:34,h0:0,h1:8,k:'slider',n:'Family room pocket sliders'},
    {d:'X',c:51.9,a:39.3,b:43.5,h0:1.5,h1:7.5,k:'win',n:'Primary bay window facing the pool'},
    {d:'Y',c:44.5,a:48.7,b:51.3,h0:1.5,h1:7.5,k:'win',n:'Primary bay side window'},
    {d:'X',c:46.3,a:37.5,b:46.2,h0:0,h1:8.5,k:'open'},
    {d:'Y',c:38.7,a:46.3,b:52,h0:0,h1:9,k:'open'},
    {d:'Y',c:52.55,a:30.2,b:32.3,h0:0,h1:9.5,k:'open'},
    {d:'Y',c:53.5,a:27.2,b:30.2,h0:0,h1:8,k:'open'},
    {d:'Y',c:52.55,a:44,b:46.4,h0:0,h1:9.5,k:'open'},
    {d:'X',c:44,a:54.7,b:59.2,h0:0,h1:8,k:'open'},
    {d:'X',c:44,a:53,b:54.55,h0:0,h1:6.8,k:'door',n:'Closet door (shower bath side)'},
    {d:'Y',c:53.5,a:24.8,b:27.05,h0:0,h1:6.8,k:'sdoor',n:'Toilet room door (room not scanned)'},
    {d:'X',c:46.35,a:50.3,b:57,h0:0,h1:9.5,k:'open'},
    {d:'X',c:30.2,a:51,b:58.9,h0:0,h1:9.5,k:'open'},
    {d:'X',c:34.7,a:54.5,b:57.1,h0:0,h1:6.8,k:'door',n:'Closet door (tub bath side)'},
    {d:'Y',c:59,a:25,b:29.6,h0:3,h1:8,k:'block',n:'Glass block window over the tub'},
    {d:'X',c:50.9,a:55.6,b:58.6,h0:4,h1:6.6,k:'obs',n:'Shower window (obscure glass)'},
    {d:'Y',c:59,a:47.6,b:50.3,h0:4,h1:6.6,k:'obs',n:'Shower window (obscure glass)'},
    {d:'Y',c:50.1,a:47.2,b:49.8,h0:0,h1:6.8,k:'xdoor',n:'Exterior door, shower bath to lanai'},
    {d:'Y',c:20.1,a:29.5,b:32.4,h0:0,h1:7,k:'open'},
    // Door leaves are drawn open at 90 degrees, hinged at a and swinging toward +c unless hinge:'b' or swing:-1 says otherwise.
    // Laundry door: its jamb sits at the corner by the Bedroom 3 door (seen in the hall frame of your video). The leaf is not in the hall in that frame;
    // that it swings into the laundry on the south jamb, to rest on the south wall, is a guess.
    {d:'X',c:29.1,a:13.7,b:16.3,h0:0,h1:6.8,k:'door',swing:-1,n:'Laundry door'},
    {d:'X',c:21.1,a:14,b:16.7,h0:0,h1:6.8,k:'door',n:'Door from laundry to garage'},
    {d:'X',c:21.1,a:1.2,b:5.8,h0:0,h1:6.8,k:'cdoor',n:'Bedroom 3 closet doors'},
    {d:'X',c:34.9,a:6.3,b:10.8,h0:0,h1:6.8,k:'cdoor',n:'Bedroom 4 closet doors'},
    {d:'X',c:32.75,a:13.3,b:16.7,h0:0,h1:8,k:'open'},
    {d:'X',c:35,a:11.12,b:16.4,h0:0,h1:8,k:'open'},
    {d:'Y',c:13.9,a:34.7,b:37.3,h0:0,h1:8,k:'open'},
    // No wall across the east end of the Bedroom 4 closet: it runs through to the back of the vestibule's angled wall (guess; not scanned).
    {d:'Y',c:11.3,a:32.4,b:35.3,h0:0,h1:8,k:'open'},
    {d:'X',c:46.3,a:14.2,b:16.8,h0:0,h1:6.8,k:'xdoor',n:'Exterior door, Bath 4 to lanai'},
    // Bedroom 3 door opens into the bedroom, hinged on the west jamb (seen in the Bedroom 3 frame of your video).
    {d:'Y',c:13.15,a:29.6,b:32.1,h0:0,h1:6.8,k:'door',hinge:'b',swing:-1,n:'Bedroom 3 door'},
    {d:'Y',c:0,a:27.5,b:30.5,h0:2.5,h1:6.8,k:'win',n:'Bedroom 3 window'},
    {d:'Y',c:0,a:39.5,b:42.5,h0:2.5,h1:6.8,k:'win',n:'Bedroom 4 window'},
    {d:'X',c:46.3,a:8.7,b:11.6,h0:2.5,h1:6.8,k:'win',n:'Bedroom 4 rear window (from the scan)'},
    {d:'Y',c:55.7,a:17,b:20,h0:2.5,h1:6.8,k:'win',n:'Bedroom 2 window'}
  ];

  // Angled and free-standing interior walls, traced from the tour's top-down scan. p,q in feet; door: [from,to] along the wall.
  const segs = [
    {p:[40.9,18.3],q:[43.7,15.4],h:11,door:[0.25,3.8],dbl:1,n:'Bedroom 2 double doors'},
    {p:[43.7,15.4],q:[43.7,12.5],h:11},
    {p:[40.9,18.3],q:[42,19.5],h:8.5},
    {p:[51,30.2],q:[52.9,32.3],h:9.5,door:[0.2,2.7],n:'Door to tub bath'},
    {p:[50.9,29.7],q:[53.5,27.2],h:8,panel:[0.5,3.1],n:'Linen closet door'},
    {p:[50.3,46.2],q:[52.7,44],h:9.5,door:[0.3,3],n:'Door to shower bath'},
    {p:[54.7,44],q:[57,46.4],h:8},
    {p:[13.3,32.6],q:[11.4,34.9],h:8},
    {p:[11.5,35],q:[13.8,37.3],h:8,door:[0.3,3],n:'Bedroom 4 door'},
    {p:[14,37.3],q:[16.4,35.1],h:8,door:[0.35,2.9],n:'Bath 4 door'}
  ];
  // Floor patches where the finish follows an angled line rather than the room rectangle.
  const patches = [
    {pts:[[39.4,5],[43.5,12.5],[39.4,12.5]],fl:'tile',room:'foyer'},
    {pts:[[41.8,12.3],[43.7,12.3],[43.7,15.4],[41.8,17.4]],fl:'tile',room:'foyer2'},
    {pts:[[42.1,17.1],[40.9,18.3],[42.1,19.5]],fl:'carpet',room:'bed2'},
    {pts:[[50.9,29.7],[53.5,27.2],[53.6,30.3],[52.9,30.3],[52.9,32.3],[51,30.2]],fl:'tile',room:'tubbathA'},
    {pts:[[50.3,46.2],[52.7,44],[52.9,44],[52.9,46.5],[50.3,46.5]],fl:'tile',room:'showerA'},
    {pts:[[54.7,44],[59,44],[59,46.4],[57,46.4]],fl:'carpet',room:'wic'},
    {pts:[[11.5,35],[13.9,35],[13.9,37.3]],fl:'tile',room:'hall2'},
    {pts:[[11.3,32.6],[13.3,32.6],[11.4,34.9],[11.3,34.9]],fl:'carpet',room:'closets'},
    {pts:[[37.3,46.3],[38.8,46.3],[38.8,51.9],[38.7,51.9],[37.3,49.7]],fl:'carpet',room:'bay',ceil:8.5},
    {pts:[[44.4,46.3],[46.3,46.3],[44.4,48.3]],fl:'carpet',room:'bay',ceil:8.5}
  ];
  // Windows on angled exterior walls, and walls that stop short of the ceiling.
  const envWin = [{p:[38.7,51.9],a:0.45,b:2.15,h0:1.5,h1:7.5,n:'Primary bay angled window'}];
  const wallCap = [{d:'Y',c:37.1,a:12,b:29.7,h:8.5}];
  // Enclosed spaces the scan could not see into.
  const solids = [
    {pts:[[47.5,24.6],[53.4,24.6],[53.4,27.2],[50.9,29.7],[47.5,29.7]],h:8,n:'Toilet room and linen closet off the tub bath (interiors not scanned; toilet and corner wire shelves seen in your video)'}
  ];

  // Components: the material list. y = install year (null = unknown), yb = how we know the date,
  // life = expected service life in Central Florida [low, high] years (null = no sourced figure),
  // conf = confidence in what/where it is: seen | stated | est
  const C = {
    slab:{n:'Concrete slab on grade',cat:'Structure',mat:'About 4 in. concrete over vapor barrier, thickened edge',y:1995,yb:'Listing says slab; details estimated for the era',life:[75,100],conf:'est'},
    block:{n:'Exterior block walls',cat:'Structure',mat:'8 in. concrete block with stucco (county record: CB stucco), reinforced tie beam on top (tie beam estimated)',y:1995,yb:'County record: built 1995 by Centex',life:[75,100],conf:'stated'},
    framing:{n:'Interior wall framing and drywall',cat:'Structure',mat:'2x4 wood studs at 16 in., 1/2 in. drywall, textured',y:1995,yb:'Estimated for the era',life:[75,100],conf:'est'},
    truss:{n:'Roof trusses and deck',cat:'Structure',mat:'Engineered wood trusses at 24 in., OSB or plywood deck. Strap type and nailing unknown.',y:1995,yb:'Estimated for the era',life:[100,100],conf:'est',note:'A wind mitigation inspection records the strap type and deck nailing. Layout drawn is schematic.'},
    shingle:{n:'Roof shingles',cat:'Exterior',mat:'GAF asphalt shingles over synthetic felt, 46 squares',y:2018,yb:'Permit T18022791: re-roof, final inspection passed Oct 6, 2018. Job value $16,380.',life:[15,20],conf:'stated',note:'The permit lists a 3/12 pitch; the model draws the roof steeper, as it looks in your video. Insurers often ask for proof of remaining life once a shingle roof passes 15 years (2033). A past hurricane roof leak was reported; ask for the repair invoice.',prev:{until:2018.75,color:'#5c5a55',label:'Original roof from November 1994 (permit T94005842)'}},
    skylight:{n:'Skylights (3)',cat:'Exterior',mat:'Curb-mounted fixed skylights over the family room',y:1995,yb:'Look original in photos; not confirmed',life:[20,30],lifeSrc:'no sourced figure; common trade range',conf:'seen',note:'Old skylights are a common leak point. Check the ceiling around them.'},
    stucco:{n:'Stucco',cat:'Exterior',mat:'Cement stucco applied to block, textured',y:1995,yb:'Listing says stucco',life:[25,50],conf:'stated'},
    xpaint:{n:'Exterior paint',cat:'Exterior',mat:'White body, gray trim bands',y:null,yb:'Unknown; looks fresh in video',life:[5,10],conf:'seen'},
    soffit:{n:'Soffit, fascia and gutters',cat:'Exterior',mat:'Vented aluminum soffit, gray fascia, white aluminum gutters and downspouts',y:null,yb:'Unknown',life:[20,40],lifeSrc:'no sourced figure',conf:'seen'},
    window:{n:'Windows',cat:'Exterior',mat:'Aluminum single-hung, likely single pane; arched fixed units at the front',y:1995,yb:'Assumed original',life:[15,20],conf:'seen'},
    gblock:{n:'Glass block window',cat:'Exterior',mat:'Glass block panel at the primary tub',y:1995,yb:'Assumed original',life:[50,100],lifeSrc:'no sourced figure',conf:'seen'},
    slider:{n:'Sliding glass doors',cat:'Exterior',mat:'Aluminum pocket sliders, family room to lanai',y:1995,yb:'Assumed original',life:[20,30],conf:'seen'},
    entry:{n:'Front doors',cat:'Exterior',mat:'Double doors with oval decorative glass, half-round transom',y:null,yb:'Unknown',life:[20,40],lifeSrc:'no sourced figure',conf:'seen'},
    gdoor:{n:'Garage door',cat:'Exterior',mat:'White steel sectional, 16 ft, with horizontal reinforcement struts',y:null,yb:'Unknown',life:[10,30],conf:'seen'},
    opener:{n:'Garage door opener',cat:'Systems',mat:'LiftMaster 1/3 HP chain drive',y:null,yb:'Unknown; looks old in video',life:[10,15],conf:'seen',specs:[['Brand','LiftMaster','seen'],['Motor','1/3 HP','seen'],['Drive','Chain','seen'],['Power','120 V ceiling outlet','seen'],['Safety sensors','Not checked','guess']]},
    tile:{n:'Ceramic floor tile',cat:'Interior',mat:'Cream ceramic tile, about 12 in.',y:1995,yb:'Looks original; not confirmed',life:[75,100],conf:'seen'},
    carpet:{n:'Carpet',cat:'Interior',mat:'Brown cut-pile carpet',y:null,yb:'Unknown',life:[8,10],conf:'seen'},
    ipaint:{n:'Interior paint',cat:'Interior',mat:'Light gray-green walls, white trim',y:2026,yb:'Looks recent; year assumed from the pre-listing update',life:[7,10],lifeSrc:'no sourced figure',conf:'seen'},
    idoor:{n:'Interior doors',cat:'Interior',mat:'White two-panel arch-top hollow-core doors, lever handles',y:null,yb:'Unknown',life:[30,50],lifeSrc:'no sourced figure',conf:'seen'},
    cab:{n:'Kitchen cabinets',cat:'Interior',mat:'Raised-panel boxes and doors, repainted greige',y:1995,yb:'Boxes look original; paint is recent',life:[50,50],conf:'seen',prev:{until:2026,color:'#b98f5a',label:'Original finish before repaint (assumed)'}},
    counter:{n:'Countertops (kitchen and baths)',cat:'Interior',mat:'White quartz with gray veining',y:2026,yb:'Listing says recently updated; year assumed',life:[100,100],conf:'stated',prev:{until:2026,color:'#cdbf9f',label:'Earlier countertops (assumed laminate)'}},
    splash:{n:'Kitchen backsplash',cat:'Interior',mat:'White subway tile',y:2026,yb:'Looks recent; year assumed',life:[75,100],conf:'seen'},
    ksink:{n:'Kitchen sink, faucet and disposal',cat:'Interior',mat:'Stainless double-bowl undermount sink, pull-down faucet, disposal',y:2026,yb:'Looks recent; year assumed',life:[12,20],conf:'seen'},
    appl:{n:'Kitchen appliances',cat:'Interior',mat:'White side-by-side refrigerator, electric range, over-range microwave, dishwasher',y:null,yb:'Unknown; not new',life:[9,15],conf:'seen'},
    lights:{n:'Ceiling fans and light fixtures',cat:'Interior',mat:'Ceiling fans in the family room and primary bedroom, five-arm chandeliers in the foyer and dining room, dome pendant in the nook, light bars over the bath mirrors',y:null,yb:'Not dated; seen in your video',life:[15,25],conf:'seen'},
    trim:{n:'Built-ins, trim and closet shelving',cat:'Interior',mat:'Painted shelves beside the fireplace, mantels, baseboards, door and window casings, chair rail in the nook, wire closet shelving, bath mirrors',y:null,yb:'Not dated; seen in your video',life:[30,60],conf:'seen'},
    vanity:{n:'Bath vanities',cat:'Interior',mat:'Painted cabinets with quartz tops, single sinks',y:2026,yb:'Tops look recent; cabinets may be original',life:[20,50],conf:'seen'},
    tub:{n:'Garden tub and tub/showers',cat:'Interior',mat:'Almond corner garden tub; two tub/shower combinations with 4 in. white wall tile and beige band',y:1995,yb:'Look original',life:[30,50],lifeSrc:'no sourced figure',conf:'seen'},
    shower:{n:'Primary shower',cat:'Interior',mat:'Tiled walk-in shower, framed obscure-glass enclosure',y:1995,yb:'Looks original',life:[30,50],lifeSrc:'no sourced figure',conf:'seen'},
    toilet:{n:'Toilets',cat:'Interior',mat:'Two-piece toilets, some almond',y:null,yb:'Mixed ages',life:[50,100],conf:'seen'},
    laundry:{n:'Washer, dryer and utility sink',cat:'Interior',mat:'Top-load washer, dryer, plastic utility sink',y:null,yb:'Unknown; may not convey',life:[10,13],conf:'seen'},
    pex:{n:'Water supply piping',cat:'Systems',mat:'White PEX with crimp rings at the fixtures seen (primary vanity, kitchen sink)',y:2019,yb:'Permit P19013868: whole-house re-pipe, final inspection passed Dec 17, 2019',life:[40,40],conf:'stated',note:'The 2019 re-pipe replaced the original plumbing and did not reuse the garage manifold, which is cut off and abandoned. Routes drawn are estimates: PEX from the water service and water heater through the attic, dropping inside walls to each fixture.',specs:[['Material','White PEX, crimp-ring fittings','seen'],['Layout','Branches through the attic, not home runs to a manifold','guess'],['Fixture shutoffs','Stop valves at each fixture','seen'],['Main shutoff','Not located','guess']]},
    manifold:{n:'Original plumbing manifold (abandoned)',cat:'Systems',mat:'Gray plastic home-run manifold, two stacked blocks with red and blue port labels. Cut off and left in the wall; nothing in the house runs through it now.',y:1995,yb:'Assumed original to the house (a guess)',life:null,conf:'seen',note:'You report the lines are cut and it was never reconnected after the 2019 PEX re-pipe. Manifolds of this type were commonly installed with gray polybutylene tubing in the mid-1990s, so the cut stubs behind it may be polybutylene. Have the inspector confirm the stubs are dead (not capped under pressure) and that no gray pipe is still in service anywhere.',specs:[['Type','Manabloc-style home-run manifold (Vanguard made the common one)','guess'],['Status','Abandoned in place, lines cut','seen'],['Original tubing','Likely gray polybutylene','guess'],['Ports','About 24, hot and cold','guess']]},
    dwv:{n:'Drain, waste and vent piping',cat:'Systems',mat:'PVC under the slab, vent stacks through the roof',y:1995,yb:'Estimated for the era',life:[50,80],conf:'est',note:'Routes drawn are estimates. A sewer camera inspection would map the real ones.'},
    wh:{n:'Water heater',cat:'Systems',mat:'Rheem electric tank with a gray jacket, tall, with a leak sensor on the wall above it',y:null,yb:'Unknown; looks recent. No permit on file. The rating label has the date.',life:[6,12],conf:'seen',specs:[['Brand','Rheem','seen'],['Product line','Performance series (gray jacket, sold at Home Depot)','guess'],['Capacity','50 gallons nominal, tall','guess'],['EnergyGuide','$419 per year on the yellow label','seen'],['Heating','Two 4,500 W elements, 240 V','guess'],['Circuit','30 A two-pole','guess'],['First-hour rating','About 61 to 62 gallons if it is the 50 gallon','guess'],['Efficiency','UEF about 0.92 to 0.93','guess'],['Tank warranty','6 or 9 years depending on model','guess']],note:'The $419 EnergyGuide figure is printed on both the 40 and 50 gallon Rheem Performance tanks, so the label alone does not settle the size.'},
    service:{n:'Electric service and meter',cat:'Systems',mat:'Underground service to a meter on the south garage wall',y:1995,yb:'Estimated',life:[60,60],conf:'seen',specs:[['Service size','200 A, 120/240 V single phase','guess'],['Feed','Underground','seen'],['Main disconnect','Possibly in the box below the meter','guess']]},
    panel:{n:'Main electrical panel',cat:'Systems',mat:'Gray flush-mounted load center in the garage with black plug-in breakers in two columns; brand not readable in the video',y:1995,yb:'Assumed original',life:[60,60],conf:'seen',note:'Read the brand off the label inside the door. Some insurers reject certain panel brands of this era.',specs:[['Brand','Not legible','seen'],['Likely makes','Square D Homeline, GE, Cutler-Hammer or Siemens were typical for 1994 to 1995 Florida tract homes','guess'],['Rating','200 A bus','guess'],['Spaces','About 40 (two columns of about 20)','seen'],['In use','Left column full, right column about two thirds full','seen'],['Main breaker','None obvious at the top; may be at the meter','guess'],['Look','Does not resemble a Federal Pacific or Zinsco panel','guess']]},
    wire:{n:'Branch wiring',cat:'Systems',mat:'Copper NM cable through the attic, dropping inside walls',y:1995,yb:'Estimated for the era',life:[100,100],conf:'est',note:'Routes drawn are representative, not traced.'},
    ah:{n:'Air handler',cat:'Systems',mat:'Dark gray vertical unit on a return plenum platform in the garage',y:null,yb:'Conflict: the report you shared says about 2 years old, but the last county A/C permit is from 2009',life:[10,15],conf:'seen',note:'The 2009 permit (H09003425) was for a 5 ton, 15 SEER system with 5 kW heat and no new ductwork. It expired with no inspection. No later A/C permit exists. Read the data plate for the real date.',specs:[['Brand','Goodman family (charcoal cabinet; a Clean Comfort filter box, a Goodman accessory brand, sits beside it)','guess'],['Model family','ARUF or ASPT multi-position air handler','guess'],['Size','5 ton, about 2,000 CFM','guess'],['Heat','Electric strip, 5 kW on the 2009 permit; 10 kW is more usual for this size','guess'],['Refrigerant','R-410A','guess'],['Power','240 V; breaker 30 to 60 A depending on the heat kit','guess'],['Condensate','Float safety switch on the drain','seen']]},
    cond:{n:'A/C condenser',cat:'Systems',mat:'Goodman outdoor unit at the southwest corner (brand read from your video)',y:null,yb:'Conflict: the report you shared says about 2 years old, but the last county A/C permit is from 2009',life:[10,15],conf:'seen',note:'If it was replaced around 2024, that work has no permit. If it is the 2009 unit, it is 17 years old and past typical life. The data plate on the unit settles it.',specs:[['Brand','Goodman','seen'],['Type','Split-system air conditioner, cooling only with electric heat indoors','guess'],['Capacity','5 ton, about 60,000 BTU/h','guess'],['Efficiency','15 SEER on the 2009 permit','record'],['Model family','GSX or SSX series (louvered wrap-around cabinet)','guess'],['Refrigerant','R-410A','guess'],['Compressor','Single-stage scroll','guess'],['Power','208/230 V single phase, 40 to 50 A two-pole breaker','guess']]},
    duct:{n:'Ductwork',cat:'Systems',mat:'Attic ductboard trunk with insulated flex branches; high wall and ceiling registers',y:1994,yb:'Original, permit H94007217. The 2009 A/C permit states no ductwork was replaced.',life:[20,25],lifeSrc:'flex duct jackets; no sourced figure',conf:'est',note:'Registers and the hall return grille are seen. Duct routes are estimates.'},
    firebox:{n:'Fireplace',cat:'Fireplace',mat:'See-through factory-built wood-burning unit, glass doors both sides, tile surround, white mantel',y:1995,yb:'County record lists the fireplace as built 1995',life:[20,30],lifeSrc:'no sourced figure; common trade range',conf:'seen',note:'Make and model unknown. The rating plate inside the opening names the unit and the only chimney it is listed for.'},
    flue:{n:'Chimney flue',cat:'Fireplace',mat:'Air-cooled double-wall metal chimney, about 11 in. inside and 13 in. outside (from a comparable unit manual)',y:1995,yb:'Estimated',life:[20,30],lifeSrc:'no sourced figure',conf:'est',note:'Drawn straight up from the firebox: the chase on the roof sits directly above it. Needs 2 in. clearance to framing, a firestop at the ceiling and an insulation shield in the attic.'},
    chase:{n:'Chimney chase and cap',cat:'Fireplace',mat:'Wood-framed chase with stucco, sheet-metal chase cover and termination cap',y:1995,yb:'Frame assumed original; cover age unknown',life:[8,20],conf:'seen',note:'The metal chase cover is the usual leak point on this kind of chimney. Ask for a Level 2 chimney inspection.'},
    alarm:{n:'Alarm system',cat:'Systems',mat:'ADT keypad and sensors',y:null,yb:'Unknown',life:null,conf:'seen'},
    pool:{n:'Pool and spa shell',cat:'Pool',mat:'Concrete pool about 11 x 19 ft with raised spillover spa, dark blue waterline tile',y:1996,yb:'Permit B96003833: pool built March to May 1996, final inspection May 31, 1996. About 250 sq ft. Surface age unknown.',life:[25,50],conf:'seen',note:'The shell is 30 years old. The interior finish is on a 10 to 20 year cycle; ask when it was last resurfaced.'},
    deck:{n:'Pool deck and lanai slab',cat:'Pool',mat:'Painted concrete',y:1996,yb:'Assumed built with the pool in 1996',life:[25,50],lifeSrc:'no sourced figure',conf:'seen'},
    cage:{n:'Screen enclosure',cat:'Pool',mat:'White aluminum frame, mansard roof, fiberglass screen',y:1996,yb:'County record: screen enclosure built 1996',life:[25,40],lifeSrc:'frame; no sourced figure. Screens 8 to 12 years.',conf:'seen'},
    pump:{n:'Pool pump, filter and chlorinator',cat:'Pool',mat:'Pump, cartridge filter, inline chlorinator, spa air blower, PVC plumbing',y:null,yb:'Unknown',life:[5,10],conf:'seen',specs:[['Filter','Cartridge type, tan tank','seen'],['Pump','1 to 1.5 HP; single or variable speed not known','guess'],['Filter label','On the tank lid, too small to read in the video','seen'],['Sanitizer','Inline tablet chlorinator','seen'],['Spa air blower','Gray dome unit on a post beside the heater','seen'],['Power','230 V on a timer or switch at the wall','guess']]},
    heater:{n:'Pool and spa heater',cat:'Pool',mat:'Hayward gas heater with touchscreen',y:null,yb:'Unknown. No gas or mechanical permit on file.',life:[3,8],conf:'seen',specs:[['Brand','Hayward (name moulded into the side panel)','seen'],['Model family','Universal H-Series','guess'],['Rating label','On the front panel, too small to read in the video','seen'],['Fuel','Propane, from the tank on the south side','guess'],['Output','250,000 BTU/h (the line runs 150,000 to 400,000)','guess'],['Efficiency','About 83 to 84 percent','guess'],['Power','120 or 240 V control circuit, 15 A','guess'],['Controls','Touchscreen on the front','seen']]},
    propane:{n:'Propane tank and gas line',cat:'Pool',mat:'White upright above-ground tank on the south side',y:null,yb:'Unknown',life:null,conf:'seen',note:'Ask whether the tank is owned or leased. Line route to the heater is estimated.',specs:[['Shape','Upright cylinder with a top collar','seen'],['Size','About 120 gallons','guess'],['Serves','Pool and spa heater only','guess'],['Line','Buried, route not seen','guess']]},
    poolpipe:{n:'Pool plumbing',cat:'Pool',mat:'Buried PVC: skimmer and drain suction, returns, spa lines',y:null,yb:'Unknown',life:[60,60],conf:'est',note:'Routes drawn are estimates.'},
    fence:{n:'Privacy fence',cat:'Site',mat:'White vinyl privacy fence with gates (installer tag seen)',y:2018,yb:'Permit F18011786, June 2018',life:[20,30],lifeSrc:'no sourced figure',conf:'seen'},
    drive:{n:'Driveway and walk',cat:'Site',mat:'Broom-finish concrete, stained',y:1995,yb:'Looks original',life:[25,50],lifeSrc:'no sourced figure',conf:'seen'},
    lanai:{n:'Covered lanai',cat:'Exterior',mat:'Under the main roof, 315 sq ft per the county record, textured ceiling, ceiling fans, square posts',y:1995,yb:'Assumed original',life:[75,100],conf:'seen'}
  };

  const floorOf = {tile:'tile',carpet:'carpet',concrete:'slab'};

  // Finish options for the swap tool. life = expected years (Florida chart where one exists).
  const swaps = {
    floor:[
      {id:'asis',n:'Keep current'},
      {id:'carpet',n:'New carpet',color:'#8b7a68',tex:'carpet',life:[8,10]},
      {id:'lvp',n:'Luxury vinyl plank, oak tone',color:'#b08a5e',tex:'plank',life:[25,25]},
      {id:'wood',n:'Engineered wood, walnut tone',color:'#6e4a33',tex:'plank',life:[50,100]},
      {id:'porcelain',n:'Large porcelain tile, light gray',color:'#c9cbc8',tex:'bigtile',life:[75,100]},
      {id:'concrete',n:'Polished concrete',color:'#9a9c9b',tex:'concrete',life:[75,100]}],
    walls:[
      {id:'asis',n:'Keep current'},
      {id:'white',n:'Warm white',color:'#efece4',life:[7,10]},
      {id:'greige',n:'Greige',color:'#cfc8ba',life:[7,10]},
      {id:'sage',n:'Sage',color:'#b7c2ad',life:[7,10]},
      {id:'navy',n:'Deep navy',color:'#3a4a5e',life:[7,10]}],
    counter:[
      {id:'asis',n:'Keep current'},
      {id:'granite',n:'Dark granite',color:'#3d3b3a',tex:'deck',life:[100,100]},
      {id:'butcher',n:'Butcher block',color:'#b88b54',tex:'plank',life:[20,30]},
      {id:'concrete',n:'Cast concrete',color:'#8f918f',life:[50,100]}],
    cab:[
      {id:'asis',n:'Keep current'},
      {id:'white',n:'White shaker',color:'#f1f0ec',life:[50,50]},
      {id:'navy',n:'Navy',color:'#2f3e55',life:[50,50]},
      {id:'oak',n:'Natural oak',color:'#c49a63',life:[50,50]}],
    roof:[
      {id:'asis',n:'Keep current'},
      {id:'charcoal',n:'Charcoal architectural shingle',color:'#3a3c40',life:[15,20]},
      {id:'metal',n:'Standing seam metal, light gray',color:'#aeb4b8',tex:'seam',life:[17,20]},
      {id:'tile',n:'Concrete tile, terracotta',color:'#a8644a',life:[80,100],warn:'Tile is far heavier than shingles. The trusses would need an engineer to sign off.'}],
    exterior:[
      {id:'asis',n:'Keep current'},
      {id:'sand',n:'Sand',color:'#d9cdb6',life:[5,10]},
      {id:'slate',n:'Slate blue',color:'#7f8f9c',life:[5,10]},
      {id:'char',n:'Charcoal',color:'#4a4d50',life:[5,10]}]
  };

  // Timeline events. b = basis: official | aggregator | listing | you | estimate
  const events = [
    ['1993-12','Dec 17, 1993: Waterford Property Holdings Inc sells the vacant lot to Centex Real Estate Corp in a multi-lot deed ($21,600).','official'],
    ['1994-08','Aug 29, 1994: county issues the new-house permit (B94014479). Plumbing, electrical, A/C and roof permits follow through December.','official'],
    ['1995-01','Jan 13, 1995: Centex, the builder, sells the new house to Darryl L Colwell for $134,000. Fireplace is original. A 46 ft wood side fence is permitted the same day.','official'],
    ['1996-03','Mar 21, 1996: pool permit issued (B96003833). Steel inspected Apr 1, deck slab Apr 12, final May 31, 1996. Spa and screen enclosure date from the same year.','official'],
    ['2009-09','Sep 24, 2009: A/C change-out permit (H09003425): 5 ton, 15 SEER, 5 kW heat, no new ductwork. It expired in 2010 with no inspection.','official'],
    ['1999-03','Mar 30, 1999: Colwell sells to Centex Homes for $190,000 (a builder buy-back or trade-in).','official'],
    ['1999-06','Jun 17, 1999: Centex Homes resells to Matthew E Kinney and Alison Brady Kinney for $175,000.','official'],
    ['2000-07','Jul 17, 2000: the Kinneys sell to Louis W Cortes and Sonia E Cortes for $189,000. Last priced sale.','official'],
    ['2013-10','First rental ad, asking $1,850 a month','aggregator'],
    ['2014-02','Feb 13, 2014: the Cortes family moves title into the Cortes Family Revocable Living Trust ($100 deed). Tax bill jumps this year, consistent with homestead ending.','official'],
    ['2016-02','Feb 4, 2016: 514 Key Ct, LLC formed with the state.','official'],
    ['2016-07','Jul 20, 2016: the trust deeds the house to 514 Key Ct LLC ($100 trustee deed). Same family, new title holder.','official'],
    ['2018-06','Jun 6, 2018: fence permit (F18011786), the white vinyl privacy fence.','official'],
    ['2018-09','Sep 10, 2018: re-roof permit (T18022791). 46 squares of GAF shingles over synthetic felt, $16,380. Final inspection passed Oct 6, 2018.','official'],
    ['2019-12','Dec 16, 2019: whole-house re-pipe permit (P19013868). Final inspection passed the next day.','official'],
    ['2023-01','Last rental ad found, asking $2,850 a month','aggregator'],
    ['2024-01','A/C said to be replaced around now (report you shared). No county permit exists for it.','estimate'],
    ['2026-08','Listed for sale Aug 27 at $585,000. Kitchen and baths updated with quartz before listing (year assumed).','listing'],
    ['2026-09','Price cut to $575,000 (Sep 10)','listing'],
    ['2026-10','Price cut to $550,000 (Oct 19), then removed (Oct 27)','listing'],
    ['2026-11','Relisted at $575,000 (Nov 15). Your exterior video is dated Nov 30.','listing'],
    ['2026-12','Price cut to $560,000 (Dec 16).','listing'],
    ['2033-10','Roof reaches 15 years: insurers may ask for proof of remaining life','estimate']
  ];

  // Chain of title from the Orange County Property Appraiser sales history (public record).
  const owners = [
    {who:'Waterford Property Holdings Inc (developer)',from:'before 1993',to:'Dec 17, 1993',held:'land only',note:'Sold the vacant lot to the builder in a multi-lot deed, $21,600. Book 4679, page 2636.',t:1993.96},
    {who:'Centex Real Estate Corp (builder)',from:'Dec 17, 1993',to:'Jan 13, 1995',held:'about 13 months',note:'Built the house. Warranty deed to the first owner, $134,000. Book 4844, page 4715.',t:1995.04},
    {who:'Darryl L Colwell',from:'Jan 13, 1995',to:'Mar 30, 1999',held:'4 years 2 months',note:'First owner. Added a wood side fence in 1995 and the pool, spa and screen enclosure in 1996.',t:1999.25},
    {who:'Centex Homes',from:'Mar 30, 1999',to:'Jun 17, 1999',held:'79 days',note:'Bought for $190,000 and resold for $175,000. A builder buy-back or trade-in. No changes on record.',t:1999.46},
    {who:'Matthew E Kinney and Alison Brady Kinney',from:'Jun 17, 1999',to:'Jul 17, 2000',held:'13 months',note:'Paid $175,000, sold for $189,000. No changes on record.',t:2000.54},
    {who:'Louis W Cortes and Sonia E Cortes',from:'Jul 17, 2000',to:'Feb 13, 2014',held:'13 years 7 months',note:'Paid $189,000. Likely owner-occupied until about 2013, then rented. A/C change-out permit in 2009.',t:2014.12},
    {who:'Cortes Family Revocable Living Trust',from:'Feb 13, 2014',to:'Jul 20, 2016',held:'2 years 5 months',note:'$100 deed from the Cortes family to their trust. Rental period.',t:2016.55},
    {who:'514 Key Ct LLC',from:'Jul 20, 2016',to:'present',held:'10 years 5 months',note:'$100 trustee deed. Same family, held as a rental through 2023. Permitted work in this period: vinyl fence and re-roof in 2018, whole-house re-pipe in 2019. The 2026 kitchen and bath update is also theirs. The Cortes family has controlled the house for 26 years.',t:2027.04}
  ];

  const openItems = [
    ['Expired permits','Three county permits expired without a final inspection: the 2009 A/C change-out (H09003425), the 1996 pool electrical (E96003901) and a 1995 wood fence (B95000476). By state law the county cannot penalize an arms-length buyer for them and may close permits over 6 years old without an inspection. Still open: whether the seller closes them before closing, and who the contractors were.'],
    ['A/C age','The report you shared says about 2 years old, but the last A/C permit is 2009 and none exists since. The county requires a mechanical permit for any A/C replacement, so a recent change-out would be unpermitted work. Still open: read the data plates on the condenser and air handler, and run a parcel search of county permits.'],
    ['Unpermitted items','No permit on file for the water heater, the gas pool heater or the propane line. The county requires a plumbing permit for a water heater change-out and its gas permit covers pool heaters, so each should have one. Still open: a parcel search to rule out permits filed under another address spelling; ask the seller for install dates and paperwork.'],
    ['Interior dimensions','Rooms are traced from the listing tour\'s top-down scan and agree with the county footprint within about half a foot. Angled walls are squared off, and the garage and closets were not scanned.'],
    ['Polybutylene','The 2019 re-pipe was permitted and passed inspection, and the old garage manifold is cut off and abandoned. Still have the inspector confirm the stubs behind it are dead and no gray pipe remains in service in the attic or on the line from the meter.'],
    ['Liens and mortgages','The deed chain is complete, but liens, mortgages and open permits were not searched. Your title commitment covers them.'],
    ['Fireplace','Make and model unknown. Photograph the rating plate; get a Level 2 chimney inspection before using it.'],
    ['Electrical panel','Brand and amperage not readable in the video.'],
    ['Pool','Built 1996. Surface age and whether the propane tank is owned or leased are unknown.'],
    ['Walkthrough audio','Anything said on camera was not captured. Tell me what the narrator pointed out.']
  ];

  const tax = [[2017,5082.36],[2018,5141.93],[2019,5382.86],[2020,5652.33],[2021,5573.67],[2022,6300.14],[2023,7039.00],[2024,7886.03],[2025,8565.87],[2026,8757.16]];

  return {TODAY,scale:[1,1],envelope,rooms,cuts,segs,patches,solids,envWin,wallCap,C,floorOf,swaps,events,owners,openItems,tax};
})();
