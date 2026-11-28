(* The paddle game in a window, with the interpretation chosen on
   the command line:

     dune exec projects/gui/paddle.exe -- [DRIVER] [TICKS]

   DRIVER is signal (the default), effect, lwd or incremental. With
   TICKS the window closes by itself after that many logical ticks;
   otherwise the game runs until the window is closed. *)
open Display
open Bogue_host

let arguments () =
  let arg i =
    if Array.length Sys.argv > i then Sys.argv.(i) else "" in
  (if arg 1 = "" then "signal" else arg 1),
  int_of_string_opt (arg 2)

(* Leave the window's main loop once [ticks] ticks were played. *)
let limited ticks (driver : driver) : driver =
  let played = ref 0 in
  {driver with advance = (fun input ->
     if Some !played = ticks then raise Bogue.Main.Exit;
     incr played; driver.advance input)}

(* $MDX part-begin=launch *)
let driver_named = function
  | "signal" -> Game_drivers.signal ()
  | "effect" -> Game_drivers.effects ()
  | "lwd" ->
    let module G = Lwd_game.Make () in G.lwd_driver
  | "incremental" ->
    let module G = Incr_game.Make () in G.incr_driver
  | name -> invalid_arg ("unknown driver: " ^ name)

let () =
  let name, ticks = arguments () in
  run_bogue ~w:660 ~h:420 (limited ticks (driver_named name))
(* $MDX part-end *)
