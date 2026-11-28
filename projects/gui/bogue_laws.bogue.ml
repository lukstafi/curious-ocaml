(* Chapter 12's Bogue host and Chapter 6's screen drawing, rendered
   off screen and checked pixel by pixel.

   Bogue's own main loop, Main.run, creates an OpenGL window, which
   SDL's dummy video driver cannot provide. So this test creates a
   plain SDL window with a software renderer, hands it to Bogue,
   and steps Bogue's loop itself, as Bogue's "embed" example does.
   No window appears: the test selects the dummy driver before
   SDL's video subsystem starts. *)
open Tsdl
open Bogue
open Display

let ok = function Ok x -> x | Error (`Msg m) -> failwith m

(* [offscreen ~w ~h board frame] runs [board], whose layout
   measures w by h in Bogue's units, and calls [frame pixel] after
   every step of the loop, until something raises Main.Exit.
   [pixel (x, y)] is the color on the window's surface, with (0, 0)
   at the top left. *)
let offscreen ~w ~h board frame =
  let pw, ph = Draw.to_pixels (w, h) in
  let window =
    ok (Sdl.create_window ~w:pw ~h:ph "test"
          Sdl.Window.windowed) in
  let renderer =
    ok (Sdl.create_renderer
          ~flags:Sdl.Renderer.(software + targettexture) window) in
  Main.make_sdl_windows ~windows:[window] board;
  let start_fps, fps = Time.adaptive_fps 60 in
  start_fps ();
  let buffer =
    Bigarray.(Array1.create int32 c_layout (pw * ph)) in
  let pixel (x, y) =
    let argb = Int32.to_int buffer.{y * pw + x} in
    (argb lsr 16) land 255, (argb lsr 8) land 255, argb land 255 in
  let started = Time.now () in
  (try
     while true do
       if Time.now () - started > 60_000 then failwith "timed out";
       ok (Sdl.set_render_draw_color renderer 0 0 0 255);
       ok (Sdl.render_clear renderer);
       Main.refresh_custom_windows board;
       ignore (Main.one_step true (start_fps, fps) board);
       ok (Sdl.render_read_pixels renderer None
             (Some Sdl.Pixel.format_argb8888) buffer (4 * pw));
       frame pixel
     done
   with Main.Exit -> ());
  Sdl.destroy_window window

(* Chapter 12: the recorded game, replayed in the window. The host
   asks for moves that follow the pointer; this driver plays the
   recorded moves instead, then leaves the main loop. *)
let paddle () =
  let w = 660 and h = 420 in
  let pw, ph = Draw.to_pixels (w, h) in
  let grey = Draw.find_color "grey" in
  let latest = ref (Game.initial, []) and shown = ref [] in
  let remaining = ref Game.recorded and closed = ref 0 in
  let inner = Game_drivers.signal () in
  let driver =
    {advance = (fun asked ->
       (* The pointer never moved from the middle cell. *)
       assert (asked.Game.move
               = toward ~target:5 (fst !latest).Game.paddle);
       match !remaining with
       | [] -> raise Main.Exit
       | input :: rest ->
         remaining := rest;
         latest := inner.advance input; !latest);
     close = (fun () -> incr closed; inner.close ())} in
  let board = Bogue_host.bogue_board ~period:10 ~w ~h driver in
  offscreen ~w ~h board (fun pixel ->
    let s = fst !latest in
    if not (List.mem s !shown) then shown := s :: !shown;
    (* The three walls, at the left, top and right edges. *)
    assert (pixel (0, ph / 2) = blue);
    assert (pixel (pw / 2, 0) = blue);
    assert (pixel (pw - 1, ph / 2) = blue);
    (* The paddle, three cells wide on the bottom row of pixels. *)
    let cw = pw / 11 and ch = ph / 7 in
    for cell = 0 to 10 do
      let expected =
        if abs (cell - s.Game.paddle) <= 1 then black else grey in
      assert (pixel (cell * cw + cw / 2, ph - 1) = expected)
    done;
    (* The ball: a red outline around its cell's center. Scenes
       have their origin at the bottom left and the window at the
       top left, so game row y is drawn ph - cy pixels down. *)
    let cx = s.Game.x * cw + cw / 2 in
    let cy = s.Game.y * ch + ch / 2 in
    let r = min cw ch / 3 in
    assert (pixel (cx + r - 1, ph - cy) = red);
    assert (pixel (cx - r + 1, ph - cy) = red);
    assert (pixel (cx, ph - cy) = grey);
    if s.Game.y <> 3 then begin      (* row 3 is the middle row *)
      assert (pixel (cx + r - 1, cy) <> red);
      assert (pixel (cx - r + 1, cy) <> red)
    end);
  (* Every tick of the recorded trace was drawn, in order, and the
     host advanced the game exactly once per tick. *)
  let reference = Game.through_stream Game.recorded in
  assert (List.rev !shown
          = Game.initial :: List.map fst reference);
  assert (!latest = List.nth reference 13);
  assert (!closed = 0)             (* closing is run_bogue's job *)

(* Chapter 6: the outlines of a honeycomb appear where the SVG
   output puts them, without a vertical flip. The task is not
   symmetric: cell (1,-1) is empty and cell (1,1) holds honey. *)
let honey () =
  let w = 400 and h = 400 in
  let pw, ph = Draw.to_pixels (w, h) in
  let brown = Draw.find_color "saddlebrown" in
  let task = Honey_shapes.task0 in
  let eaten = List.hd (Honey.optimized task) in
  let curves = Honey_shapes.draw_honeycomb ~w ~h 2 task eaten in
  let board = Honey_screen.screen_board ~w ~h curves in
  let frames = ref 0 in
  offscreen ~w ~h board (fun pixel ->
    incr frames;
    (* A color is near a point if it is on one of the nine pixels
       around it: thick lines are rasterized to within a pixel. *)
    let near (x, y) color =
      List.exists (fun dx ->
        List.exists (fun dy -> pixel (x + dx, y + dy) = color)
          [-1; 0; 1]) [-1; 0; 1] in
    assert (pixel (2, 2) = brown);
    assert (pixel (pw - 3, ph - 3) = brown);
    List.iter (fun (points, color) ->
      let px (x, y) = x * pw / w, y * ph / h in
      let (ax, ay) = px points.(0) and (bx, by) = px points.(3) in
      (* Outlines only: the middle of a cell is background. *)
      assert (pixel ((ax + bx) / 2, (ay + by) / 2) = brown);
      (* Cells are 1 or 2 pixels apart, so the 3 pixel outlines
         of neighbors overlap and the cell drawn later wins. The
         empty cells are drawn last: all six of their edges show.
         Every other cell shows on at least one edge. *)
      let visible = ref 0 in
      for i = 0 to Array.length points - 2 do
        let (x0, y0) = px points.(i) in
        let (x1, y1) = px points.(i + 1) in
        if near ((x0 + x1) / 2, (y0 + y1) / 2) color then
          incr visible
      done;
      assert (if color = black then !visible = 6 else !visible > 0)
      ) curves;
    if !frames = 3 then raise Main.Exit);
  assert (List.length curves = 19);
  (* The asymmetry that a flipped picture would get wrong. *)
  let color_of cell =
    if List.mem cell eaten then (50, 0, 50)
    else if List.mem cell task.Honey.honey then (255, 255, 0)
    else (0, 0, 0) in
  assert (color_of (1, -1) = (0, 0, 0));
  assert (color_of (1, 1) <> (0, 0, 0))

let () =
  Unix.putenv "SDL_VIDEODRIVER" "dummy";
  match Sdl.init_sub_system Sdl.Init.video with
  | Error (`Msg m) ->
    prerr_endline
      ("bogue_laws: no SDL dummy video driver, skipped: " ^ m)
  | Ok () ->
    Draw.video_init ();
    match Sys.argv with
    | [|_; "paddle"|] -> paddle ()
    | [|_; "honey"|] -> honey ()
    | _ -> invalid_arg "usage: bogue_laws (paddle | honey)"
