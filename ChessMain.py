"""
   By Paul Robert Andreini
    13 Dec 2026

   Code here is LOOSELY based on a YouTube tutorial series, whose playlist is visible at the following link:
        https://www.youtube.com/playlist?list=PLBwF487qi8MGU81nDGaeNE1EnNEPYWKY_

   This code is for EPISODE 11 (cf. Sharick Ep. 9).

   MAIN DRIVER FILE is responsible for:
    (a) handling user input;
    (b) displaying the current GameState object.
"""

## Importing relevant packages...
from ChessEngine import GameState, Move

import os
## Suppresses the unprofessional-looking print-out of the pygame-ce, SDL, and Python3 versions used here.
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame as p
p.init()
p.display.set_caption("Chess!")

#######################################################################################################################

## Defining CONSTANTS:
WIDTH = HEIGHT = 1024  ## 1024 = 2^10.
DIMENSION = 8  ## Chess board is 8x8; 8 = 2^3.
SQ_SIZE = WIDTH // DIMENSION  ## 2^10 / 2^3 = 2^7; double-divide is integer division.
PIECES = {}  ## Empty (for now) dictionary to store the image files for each piece.

## For colors, we will use the same as seen on Chess.com, specified via an (R,G,B)-tuple.
LIGHT = p.Color((235, 236, 211))  ## Light color is OFF-WHITE.
DARK = p.Color((122, 148, 90))    ## Dark color is DARK-GREEN.
COLORS = [LIGHT, DARK]
ALPHA = 150  ## How opaque do we want highlights to be, on the open set [0, 255] (larger num ==> more opaque)?

## For animations and resizing the window.
MAX_FPS = 60       ## For animations later on...
MIN_SIDE_LEN = 32  ## In pixels, the minimum-possible side length of the board window.
SETTLED_MS = 250   ## If the window size has not changed in this many milliseconds, then update the display output!

## Creating FONT CONSTANTS that are much-cheaper to create only once than re-recreating every frame...
_LABEL_FONT_CACHE = {}
_MATE_FONT_CACHE = {}
_MATE_TEXT_CACHE = {}

#######################################################################################################################

## Defining STATIC FUNCTIONS.

def get_label_font(sq_size: int) -> p.font.Font:
    """
       Returns a cached label font, scaled to the current square size.
        At the default 128-px square this gives the original 20-px font.
    """
    size = max(10, (sq_size * 5) // 32)
    if size not in _LABEL_FONT_CACHE:
        _LABEL_FONT_CACHE[size] = p.font.SysFont(name="Arial", size=size, bold=True, italic=False)
    return _LABEL_FONT_CACHE[size]


def get_mate_font(sq_size: int) -> p.font.Font:
    """
       Returns a cached font for the end-of-game message, scaled to the current square size.
        At the default 128-px square this gives the original 80-px font.
    """
    size = max(20, (sq_size * 5) // 8)
    if size not in _MATE_FONT_CACHE:
        _MATE_FONT_CACHE[size] = p.font.SysFont(name="Palatino", size=size, bold=True, italic=False)
    return _MATE_FONT_CACHE[size]


def load_piece_images(sq_size: int):
    """
       Initializes a dictionary (GLOBAL scope) of image files for each piece.
        Need to use the "global" keyword to modify a global-variable within the scope of this function.
    """
    global PIECES

    colors = ['w', 'b']
    types = ['P', 'N', 'B', 'R', 'Q', 'K']

    for c in colors:
        for t in types:
            PIECES[f"{c}{t}"] = p.transform.scale(p.image.load(f"pieces/{c}{t}.png"), (sq_size, sq_size))


def draw_board(win, sq_size: int, gs: GameState, offset_x: int=0, offset_y: int=0):
    """
       Draws the squares on the board, then the rank/file labels.
        N.B. the rhyming mnemonic: WHICHEVER perspective, the BOTTOM-RIGHT square is ALWAYS LIGHT!
    """
    ## Squares.
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            p.draw.rect(win, COLORS[(r + c) % 2],
                        p.Rect(offset_x + c * sq_size, offset_y + r * sq_size, sq_size, sq_size))

    font = get_label_font(sq_size)
    pad = max(2, sq_size // 30)  ## Small gap from the square's edge.

    ## RANK labels: top-left corner of each square in the left-most column.
    ##  Label color is the OPPOSITE of the square color, so it is always readable.
    for r in range(DIMENSION):
        text = Move.flipped_rows_to_ranks[r] if gs.flipped else Move.rows_to_ranks[r]
        label = font.render(text, True, COLORS[(r + 1) % 2])
        win.blit(label, (offset_x + pad, offset_y + r * sq_size + pad))

    ## FILE labels: bottom-right corner of each square in the bottom row.
    for c in range(DIMENSION):
        text = Move.flipped_cols_to_files[c] if gs.flipped else Move.cols_to_files[c]
        label = font.render(text, True, COLORS[c % 2])
        win.blit(label, (offset_x + (c + 1) * sq_size - label.get_width() - pad,
                         offset_y + DIMENSION * sq_size - label.get_height() - pad))


def draw_pieces(win, sq_size: int, gs: GameState, offset_x: int=0, offset_y: int=0, skip=None):
    """
       Draws the pieces on top of the squares on the board.
        'skip' is a BOARD-array (row, col) whose piece is NOT drawn (it is being dragged, so drawn elsewhere).
    """
    board = gs.board

    for r in range(DIMENSION):
        for c in range(DIMENSION):
            piece = board[r][c]

            if piece != "--" and (r, c) != skip:
                row = r if not gs.flipped else 7 - r
                col = c if not gs.flipped else 7 - c

                ## If the square has a piece on it (i.e., NOT empty), then draw it!
                win.blit(PIECES[piece], p.Rect(offset_x + col * sq_size, offset_y + row * sq_size, sq_size, sq_size))


def board_flip_str(fl: bool) -> str:
    if not fl:
        return "Flipping the board's perspective now: White --> Black at the bottom!"
    else:
        return "Flipping the board's perspective now: Black --> White at the bottom!"


def pawn_promo_console_text(desired_promo_piece: str) -> str:
    """
       Returns a string (to be PRINTED ON THE CONSOLE, not shown on the screen) reflecting the player's latest
        choice for a pawn-promotion piece.
    """
    string = f"I will promote all future pawns to a {desired_promo_piece} "
    string += "unless a player chooses otherwise in the future."
    return string


def decline_draw_offer(gs: GameState) -> bool:
    """
       Cancels an open draw-offer. The offer temporarily switched the side to move, so this switches it back.
        Returns True if an offer was canceled, so the caller knows to regenerate valid_moves.
    """
    if not gs.draw_offered:
        return False
    gs.draw_offered = False
    gs.draw_offered_by_white = None
    gs.white_to_move = not gs.white_to_move
    print("Draw offer declined.")
    return True


def board_layout(screen) -> tuple:
    """
       Returns (sq_size, offset_x, offset_y) for the CURRENT display surface.
        Window square: offsets are 0.  Window mid-drag (non-square): board is the largest centered square.
    """
    w, h = screen.get_size()
    sq_size = max(1, int(min(w, h)) // DIMENSION)
    board_px = sq_size * DIMENSION
    return sq_size, (w - board_px) // 2, (h - board_px) // 2


def screen_to_square(mx, my, sq_size: int, offset_x: int, offset_y: int, flipped: bool):
    """
       Converts a screen-pixel (x, y) into a BOARD-array (row, col), accounting for the perspective.
        Returns None if the pixel is outside the board.
    """
    col = (mx - offset_x) // sq_size
    row = (my - offset_y) // sq_size
    if not (0 <= col < DIMENSION and 0 <= row < DIMENSION):
        return None
    if flipped:
        return 7 - row, 7 - col
    return row, col


def square_to_pixel(r: int, c: int, sq_size: int, offset_x: int, offset_y: int, flipped: bool) -> tuple:
    """
       Converts a BOARD square (row, col) to the top-left PIXEL of that square on screen,
        accounting for both the board's perspective (flipped) and its offset within the window.
    """
    if flipped:
        r, c = 7 - r, 7 - c
    return offset_x + c * sq_size, offset_y + r * sq_size


def attempt_move(gs: GameState, valid_moves, start, end) -> bool:
    """
       Builds a candidate Move from two BOARD-array (row, col) tuples and makes it ONLY if it is in valid_moves.
        Returns True if the move was made, False otherwise.
    """
    candidate = Move(start_square=start, end_square=end, b=gs.board)
    for valid_move in valid_moves:
        if candidate == valid_move:  ## Compares move_id, so only the start and end squares matter here.
            print(gs.get_move_text(m=valid_move, vm_list=valid_moves))  ## Must print BEFORE make_move!
            gs.make_move(valid_move)  ## Make the ENGINE's move object, which carries the correct flags.
            return True
    return False


def snap_when_settled(rs: dict):
    """
       Call once per frame. Does NOTHING while the size is still changing (i.e., during a click-n-drag resize).
        Once the size has been stable for SETTLE_MS, calls set_mode() ONCE to resize the window to a square
        whose side_len is a multiple of 8, and RETURNS the new display surface. Otherwise, it returns None.
        'rs' is a small dict holding the resize-tracking state.
    """
    size = p.display.get_window_size()
    now = p.time.get_ticks()

    if size != rs["size"]:  ## Still changing: reset the timer and touch nothing.
        rs["size"], rs["since"] = size, now
        return None

    if now - rs["since"] < SETTLED_MS:
        return None

    w, h = size
    last = rs["side_len"]
    raw = w if abs(w - last) >= abs(h - last) else h  ## The dimension that moved MORE is the one the user dragged.

    dw, dh = p.display.get_desktop_sizes()[0]
    side_len: int = max(MIN_SIDE_LEN, min(int(raw), int(min(dw, dh))))
    side_len -= side_len % DIMENSION
    rs["side_len"] = side_len

    if (w, h) != (side_len, side_len):
        rs["size"], rs["since"] = (side_len, side_len), now
        return p.display.set_mode((side_len, side_len), p.RESIZABLE)  ## Only after the drag has settled.
    return None


def highlight_possible_squares(win, sq_size: int, gs: GameState, valid_moves, selected,
                               offset_x: int=0, offset_y: int=0):
    """
       Highlights the piece selected (in blue) and available moves (if any) in orange.
        This works both for click-click selections and for a piece currently being dragged.
    """
    if selected is not None:
        r, c = selected

        ## Making sure that the current player selected a piece that s/he can move (his/her color).
        if gs.board[r][c][0] == ("w" if gs.white_to_move else "b"):

            ## Highlight the selected square.
            s = p.Surface((sq_size, sq_size))
            s.set_alpha(ALPHA)  ## Transparency value on the closed set [0, 255]; 0 is transparent, 255 is opaque.
            s.fill(p.Color("blue"))
            win.blit(s, square_to_pixel(r, c, sq_size, offset_x, offset_y, gs.flipped))

            ## Highlight the squares to which this piece can validly move.
            s.fill(p.Color("orange"))
            for m in valid_moves:
                if (m.start_r == r) and (m.start_c == c):
                    win.blit(s, square_to_pixel(m.end_r, m.end_c, sq_size, offset_x, offset_y, gs.flipped))


def highlight_most_recent_move(win, sq_size: int, gs: GameState, offset_x: int=0, offset_y: int=0):
    """
       Highlights (in yellow) both the starting- and ending-squares for the most-recent move.
        This convenient feature for human players allows one to identify the opponent's most-recent move.
    """
    ## If this is the beginning of the game, then there will be no "most-recent move" made.
    if len(gs.move_log) > 0:
        m = gs.move_log[-1]  ## Data about the move.

        s = p.Surface((sq_size, sq_size))
        s.set_alpha(ALPHA)  ## Transparency value in (0, 255); 0 is transparent, 255 is opaque.
        s.fill(p.Color("yellow"))
        win.blit(s, square_to_pixel(m.start_r, m.start_c, sq_size, offset_x, offset_y, gs.flipped))
        win.blit(s, square_to_pixel(m.end_r, m.end_c, sq_size, offset_x, offset_y, gs.flipped))


def animate(m: Move, win, sq_size: int, gs: GameState, clock, offset_x: int=0, offset_y: int=0):
    """
       Animating a move: making pieces move more slowly/progressively than just disappearing and reappearing.
        For CASTLING, the Rook also slides from its corner to the square the King passed over.
    """
    ## Start- and end-squares in SCREEN (row, col) coordinates, i.e., accounting for the board's perspective.
    end_r = m.end_r if not gs.flipped else 7 - m.end_r
    end_c = m.end_c if not gs.flipped else 7 - m.end_c
    start_r = m.start_r if not gs.flipped else 7 - m.start_r
    start_c = m.start_c if not gs.flipped else 7 - m.start_c

    dr = end_r - start_r
    dc = end_c - start_c

    ## CASTLING: the Rook's start- and end-columns, in SCREEN coordinates (castling never leaves the home row).
    ##  Defaulted to 0 (an int, not None) so the type-checker is satisfied; only used when m.is_castling is True.
    rook_start_sc, rook_end_sc = 0, 0
    if m.is_castling:
        rook_start_c, rook_end_c = (7, 5) if m.end_c == 6 else (0, 3)
        if gs.flipped:
            rook_start_c, rook_end_c = 7 - rook_start_c, 7 - rook_end_c
        rook_start_sc, rook_end_sc = rook_start_c, rook_end_c

    frame_count = 20

    for frame in range(frame_count + 1):
        progress_frac = frame / frame_count
        gfx_r, gfx_c = (start_r + (dr * progress_frac), start_c + (dc * progress_frac))

        win.fill(p.Color("white"))
        draw_board(win=win, sq_size=sq_size, gs=gs, offset_x=offset_x, offset_y=offset_y)
        ## Already draws the piece at its end-square ...
        draw_pieces(win=win, sq_size=sq_size, gs=gs, offset_x=offset_x, offset_y=offset_y)
        ## ... so we need to ERASE it by re-drawing the square back over it ...
        color = COLORS[(end_r + end_c) % 2]
        end_square = p.Rect(offset_x + end_c * sq_size, offset_y + end_r * sq_size, sq_size, sq_size)
        p.draw.rect(win, color, end_square)
        ## ... and we also need to draw back the captured piece (if any) ...
        ##  ... unless it's an "en-passant" move, which would draw a "phantom pawn".
        if (m.piece_captured != "--") and (not m.is_en_passant):
            win.blit(PIECES[m.piece_captured], end_square)

        ## CASTLING: the Rook's destination was also drawn by draw_pieces, so ERASE it the same way.
        if m.is_castling:
            rook_end_square = p.Rect(offset_x + rook_end_sc * sq_size, offset_y + end_r * sq_size,
                                     sq_size, sq_size)
            p.draw.rect(win, COLORS[(end_r + rook_end_sc) % 2], rook_end_square)

        ## Draw the moving piece to complete the animation protocol!
        win.blit(PIECES[m.piece_moved], (int(offset_x + gfx_c * sq_size), int(offset_y + gfx_r * sq_size)))

        ## CASTLING: slide the Rook alongside the King.
        if m.is_castling:
            rook_gfx_c = rook_start_sc + ((rook_end_sc - rook_start_sc) * progress_frac)
            rook_image = PIECES[m.piece_moved[0] + "R"]  ## Same color as the King, Rook type.
            win.blit(rook_image, (int(offset_x + rook_gfx_c * sq_size), int(offset_y + end_r * sq_size)))

        p.display.flip()
        clock.tick(MAX_FPS)


def draw_mate_text(win, message: str, pct: float=0.9):
    """
       Writes the appropriate message on screen given a "mate", i.e., at the END of the game.
        The rendered text is cached, so the font search runs only once per window size and message.
    """
    win_w, win_h = win.get_size()
    key = (win_w, win_h, pct, message)

    if key not in _MATE_TEXT_CACHE:
        target_text_width = int(win_w * pct)
        lo, hi = 1, win_h
        while lo <= hi:
            mid = (lo + hi) // 2
            test_font = p.font.SysFont(name="Palatino", size=mid, bold=True, italic=False)
            if test_font.size(message)[0] <= target_text_width:
                lo = mid + 1
            else:
                hi = mid - 1

        font = p.font.SysFont(name="Palatino", size=hi, bold=True, italic=False)
        text_object = font.render(message, True, p.Color((178, 34, 34)))  ## FireBrick.
        text_location = text_object.get_rect(center=(win_w // 2, win_h // 2))
        _MATE_TEXT_CACHE[key] = (text_object, text_location)

    text_object, text_location = _MATE_TEXT_CACHE[key]
    win.blit(text_object, text_location)


def draw_game_state(win, gs: GameState, sq_size: int, vm_list: list, selected, offset_x: int=0, offset_y: int=0,
                    skip=None):
    """
       Performs all the graphics-operations involved in displaying the current GameState object.
        Order matters: board, then highlights, then pieces (minus any being dragged).
    """
    draw_board(win=win, sq_size=sq_size, gs=gs, offset_x=offset_x, offset_y=offset_y)
    highlight_possible_squares(win=win, sq_size=sq_size, gs=gs, valid_moves=vm_list, selected=selected,
                               offset_x=offset_x, offset_y=offset_y)
    highlight_most_recent_move(win=win, sq_size=sq_size, gs=gs, offset_x=offset_x, offset_y=offset_y)
    draw_pieces(win=win, gs=gs, sq_size=sq_size, offset_x=offset_x, offset_y=offset_y, skip=skip)

#######################################################################################################################

## Main-driver function.

def main():
    ## Parameters for the window-size, especially important in click-n-drag resize operations.
    dw, dh = p.display.get_desktop_sizes()[0]
    side_len: int = min(WIDTH, int(min(dw, dh)) - 100)  ## Leave room for the title bar/menu bar on first launch.
    side_len -= side_len % DIMENSION
    ## "window operation" is called ONCE at startup; again only after a settled resize.
    window = p.display.set_mode((side_len, side_len), p.RESIZABLE)
    rs = {"size": (side_len, side_len), "since": 0, "side_len": side_len}  ## Resize-tracking state.

    clock = p.time.Clock()
    gs = GameState()  ## Initializing a new GameState object corresponds to starting a new game from the initial state.
    current_sq_size = None  ## Square size at which the pieces are currently scaled. None for now; value added later.

    valid_moves = gs.get_all_valid_moves()  ## Legal candidates for the side to move; regenerated after EVERY move.

    selected = None    ## BOARD-array (row, col) of the piece the user has picked up (or clicked), else None.
    dragging = False   ## True only while the mouse button is held down on a selected piece.
    animate_pending = False  ## True when a move was just made and still needs its animation.
    print_mate_once = False  ## Prints the result of the game only once.
    resignation_pending = False  ## True after 'L', until 'Y' confirms or anything else cancels.
    clear_board_pending = False  ## True after 'C', until 'Y' confirms or anything else cancels.
    running = True

    while running:  ## Infinite-persistence until a quit, which changes running=False.

        ## Once the drag has settled, snap to a square. set_mode returns a new surface only when it actually snapped.
        new_window = snap_when_settled(rs)
        if new_window is not None:
            window = new_window

        sq_size, offset_x, offset_y = board_layout(window)

        if sq_size != current_sq_size:  ## Expensive, so only reload when the square size actually changed.
            load_piece_images(sq_size=sq_size)
            current_sq_size = sq_size

        for e in p.event.get():  ## Clear the event-queue of events of all possible types.

            if e.type == p.QUIT:
                running = False

            ##################################################

            ## Handling KEY PRESSES.
            elif e.type == p.KEYDOWN:

                ## Any key OTHER than 'Y' cancels a pending resignation, board-reset, or draw-offer.
                ##  ('D' is excluded from the draw-cancellation, since 'D' has its own branch below.)
                if e.key != p.K_y:
                    if resignation_pending:
                        resignation_pending = False
                        print("Resignation cancelled.")
                    if clear_board_pending:
                        clear_board_pending = False
                        print("Board reset cancelled.")
                    if e.key != p.K_d and decline_draw_offer(gs):
                        valid_moves = gs.get_all_valid_moves()

                ## RESIGNATION: press 'L' to initiate, then 'Y' to confirm.
                if e.key == p.K_l:
                    if not (gs.checkmate or gs.stalemate or gs.resigned or gs.draw_agreed):
                        resignation_pending = True
                        clear_board_pending = False
                        who = "White" if gs.white_to_move else "Black"
                        print(f"{who} wants to resign. Press 'Y' to confirm your resignation, "
                              "or any other key (or click the mouse) to cancel.")

                ## DRAW OFFER: press 'D' to initiate; the turn switches to the opponent, who presses 'Y' to accept.
                elif e.key == p.K_d:
                    if not (gs.checkmate or gs.stalemate or gs.resigned or gs.draw_agreed or gs.draw_offered):
                        resignation_pending = False
                        clear_board_pending = False
                        who = "White" if gs.white_to_move else "Black"
                        opponent = "Black" if gs.white_to_move else "White"
                        gs.draw_offered = True
                        gs.draw_offered_by_white = gs.white_to_move
                        gs.white_to_move = not gs.white_to_move
                        valid_moves = gs.get_all_valid_moves()
                        print(f"{who} offers a draw. {opponent}: press 'Y' to accept; "
                              "any other key (or click the mouse) to cancel.")

                ## 'Y' confirms whichever request is pending: a draw, a resignation, or a board-reset.
                elif e.key == p.K_y:
                    if gs.draw_offered:
                        gs.draw_agreed = True
                        gs.draw_offered = False
                        gs.draw_offered_by_white = None
                        gs.draw_message = "Draw! Nobody wins!"
                        print(f"\n{gs.draw_message}\n1/2 - 1/2\n")
                    elif resignation_pending:
                        resignation_pending = False
                        who = "White" if gs.white_to_move else "Black"
                        winner = "Black" if gs.white_to_move else "White"
                        result = "0 - 1" if gs.white_to_move else "1 - 0"
                        gs.resigned_message = f"{who} resigns. {winner} wins!"
                        gs.resigned = True
                        print(f"\n{gs.resigned_message}\n{result}\n")
                        print_mate_once = True
                    elif clear_board_pending:
                        clear_board_pending = False
                        print("Restarting the game now!\n")
                        gs = GameState()
                        valid_moves = gs.get_all_valid_moves()
                        selected, dragging = None, False
                        animate_pending = False
                        print_mate_once = False

                ## UNDO when 'Z' key is pressed.
                elif e.key == p.K_z:
                    if len(gs.move_log) > 0:
                        print("Undoing the most-recent move!")
                        gs.undo_move()
                        valid_moves = gs.get_all_valid_moves()  ## The position changed, so regenerate the moves.
                        selected, dragging = None, False  ## Clear any half-finished selection or drag.
                        print_mate_once = False  ## Otherwise, the result of a game ended by mate would not re-print.
                        gs.resigned, gs.resigned_message = False, ""
                        gs.draw_agreed, gs.draw_message = False, ""
                    else:
                        print("No moves have been made!")

                ## RESET THE BOARD when 'C' key is pressed ('C' for "Clear" the board and restart).
                ##  Then press the 'Y' key to confirm (unless the game is over).
                elif e.key == p.K_c:
                    if not (gs.checkmate or gs.stalemate or gs.resigned or gs.draw_agreed):
                        clear_board_pending = True
                        resignation_pending = False
                        print("Are you sure you want to reset the board? "
                              "Press 'Y' to confirm, or any other key (or click the mouse) to cancel.")
                    else:  ## The game is OVER, so no confirmation is needed.
                        print("Restarting the game now!\n")
                        gs = GameState()
                        valid_moves = gs.get_all_valid_moves()
                        selected, dragging = None, False
                        animate_pending = False
                        print_mate_once = False
                        clear_board_pending = False
                        resignation_pending = False

                ## FLIP THE PERSPECTIVE when 'F' key is pressed (white-to-black and vice versa).
                elif e.key == p.K_f:
                    print(board_flip_str(fl=gs.flipped))
                    gs.flip()
                    selected, dragging = None, False  ## Cancel any selection; the board has been re-oriented.

                ## PAWN-PROMOTION CHOICE: sets the piece a pawn becomes upon reaching the last rank.
                ##  This is a "sticky" setting that applies to every promotion until changed (default: Queen).
                elif e.key == p.K_RETURN:
                    print(pawn_promo_console_text(desired_promo_piece="Queen"))
                    gs.desired_promo_piece = "Q"

                elif e.key == p.K_r:
                    print(pawn_promo_console_text(desired_promo_piece="Rook"))
                    gs.desired_promo_piece = "R"

                elif e.key == p.K_b:
                    print(pawn_promo_console_text(desired_promo_piece="Bishop"))
                    gs.desired_promo_piece = "B"

                elif e.key == p.K_n:
                    print(pawn_promo_console_text(desired_promo_piece="Knight"))
                    gs.desired_promo_piece = "N"

            ##################################################

            ## Handling MOUSE BUTTON PRESSED DOWN.
            ##  (a) Pressing on one of YOUR pieces picks it up (click-n-drag begins).
            ##  (b) If a piece is ALREADY selected, pressing on a different square tries to move it there.
            ##  (c) Pressing on the already-selected square de-selects it.
            elif e.type == p.MOUSEBUTTONDOWN and e.button == 1:
                ## Any click cancels a pending draw-offer, resignation, or board-reset (as with any other key).
                if decline_draw_offer(gs):
                    valid_moves = gs.get_all_valid_moves()
                if resignation_pending:
                    resignation_pending = False
                    print("Resignation cancelled.")
                if clear_board_pending:
                    clear_board_pending = False
                    print("Board reset cancelled.")

                sq = screen_to_square(e.pos[0], e.pos[1], sq_size, offset_x, offset_y, gs.flipped)

                if sq is None:  ## Clicked outside the board: just cancel any selection and skip the rest.
                    selected, dragging = None, False
                    continue

                row, col = sq  ## Unpack ONCE here, so no later line subscripts a possibly-None value.
                mover = 'w' if gs.white_to_move else 'b'

                if selected is None:
                    if gs.board[row][col][0] == mover:  ## Only pick up pieces belonging to the side to move.
                        selected, dragging = (row, col), True

                elif (row, col) == selected:
                    selected, dragging = None, False

                else:
                    if attempt_move(gs, valid_moves, selected, (row, col)):
                        valid_moves = gs.get_all_valid_moves()  ## Refresh IMMEDIATELY, so later events use fresh moves.
                        animate_pending = True
                        selected, dragging = None, False

                    elif gs.board[row][col][0] == mover:  ## Invalid target, but another of YOUR pieces: switch.
                        selected, dragging = (row, col), True

                    else:
                        selected, dragging = None, False

            ##################################################

            ## Handling MOUSE BUTTON RELEASED.
            ##  If we were dragging, dropping on a DIFFERENT square tries the move; an invalid drop leaves the piece.
            ##  Dropping OUTSIDE the board cancels. Dropping on the SAME square keeps it selected (click-click).
            elif e.type == p.MOUSEBUTTONUP and e.button == 1 and dragging:
                dragging = False
                sq = screen_to_square(e.pos[0], e.pos[1], sq_size, offset_x, offset_y, gs.flipped)

                if sq is None:
                    selected = None
                elif sq != selected:
                    if attempt_move(gs, valid_moves, selected, sq):
                        valid_moves = gs.get_all_valid_moves()  ## Refresh IMMEDIATELY, as above.
                        ## NOTE: animate_pending is deliberately NOT set here, so click-n-drag does NOT animate.
                    selected = None
                ## else: released on the origin square; keep it selected.

        ## Animate a just-completed move (one time only), then refresh nothing else: valid_moves is already fresh.
        if animate_pending and len(gs.move_log) > 0:
            animate(m=gs.move_log[-1], win=window, sq_size=sq_size, gs=gs, clock=clock,
                    offset_x=offset_x, offset_y=offset_y)
        animate_pending = False

        ## Draw the board, highlights, and the pieces (minus the one being dragged).
        window.fill(p.Color("gray"))  ## Visible only mid-drag, or if the OS refuses the square snap.
        draw_game_state(win=window, gs=gs, sq_size=sq_size, vm_list=valid_moves, selected=selected,
                        offset_x=offset_x, offset_y=offset_y, skip=selected if dragging else None)

        ## The dragged piece follows the mouse-pointer, centered on it, drawn ON TOP of everything else.
        if dragging and selected is not None:
            mx, my = p.mouse.get_pos()
            dragged_piece = gs.board[selected[0]][selected[1]]
            window.blit(PIECES[dragged_piece], (mx - sq_size // 2, my - sq_size // 2))

        ## Handling game-ending conditions...
        if gs.resigned:
            draw_mate_text(win=window, message=gs.resigned_message)
        elif gs.draw_agreed:
            draw_mate_text(win=window, message=gs.draw_message)
        elif gs.checkmate:
            if gs.white_to_move:
                draw_mate_text(win=window, message="Checkmate! Black wins!")
                if not print_mate_once:
                    print("\n0 - 1\n")
                    print_mate_once = True
            else:
                draw_mate_text(win=window, message="Checkmate! White wins!")
                if not print_mate_once:
                    print("\n1 - 0\n")
                    print_mate_once = True
        elif gs.stalemate:
            draw_mate_text(win=window, message="Stalemate! Nobody wins!")
            if not print_mate_once:
                print("\n1/2 - 1/2\n")
                print_mate_once = True

        clock.tick(MAX_FPS)
        p.display.flip()

#######################################################################################################################

if __name__ == '__main__':
    main()

## E.O.F.
