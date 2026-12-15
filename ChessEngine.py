"""
   By Paul Robert Andreini
    13 Dec 2026

   Code here is LOOSELY based on a YouTube tutorial series, whose playlist is visible at the following link:
        https://www.youtube.com/playlist?list=PLBwF487qi8MGU81nDGaeNE1EnNEPYWKY_

   This code is for EPISODE 11 (cf. Sharick Ep. 9).

   ###########################################################################

   The CastlingRights class is essentially a container (or a "vessel") for each King's castling rights on each side.

   The Move class is responsible for:
    (a) giving every possible move a UNIQUE ID, thus:
        (1) translating rank-file to row-column notation and vice versa;
        (2) keeping track of the piece moved, its square, the square the piece is moved to, and what is on that square.

   The GameState class is responsible for:
    (a) storing all the information encoding the current state of a chess game;
    (b) determining the valid moves given this state;
    (c) keeping a move log, including determining whose turn it is.
"""

class Move:
    ## Dictionary gets row-notation given rank-notation.
    ranks_to_rows = {
        "1": 7,
        "2": 6,
        "3": 5,
        "4": 4,
        "5": 3,
        "6": 2,
        "7": 1,
        "8": 0
    }
    ## Inverse-dictionary gets rank-notation given row-notation.
    rows_to_ranks = {v: k for k, v in ranks_to_rows.items()}
    ## Dictionary gets flipped-row-notation given flipped-rank-notation.
    flipped_ranks_to_rows = {
        "1": 0,
        "2": 1,
        "3": 2,
        "4": 3,
        "5": 4,
        "6": 5,
        "7": 6,
        "8": 7
    }
    ## Inverse-dictionary gets flipped-rank-notation given flipped-row-notation.
    flipped_rows_to_ranks = {v: k for k, v in flipped_ranks_to_rows.items()}

    ## Dictionary gets column-notation given file-notation.
    files_to_cols = {
        "a": 0,
        "b": 1,
        "c": 2,
        "d": 3,
        "e": 4,
        "f": 5,
        "g": 6,
        "h": 7
    }
    ## Inverse-dictionary gets file-notation given column-notation.
    cols_to_files = {v: k for k, v in files_to_cols.items()}
    ## Dictionary gets flipped-column-notation given flipped-file-notation.
    flipped_files_to_cols = {
        "a": 7,
        "b": 6,
        "c": 5,
        "d": 4,
        "e": 3,
        "f": 2,
        "g": 1,
        "h": 0
    }
    ## Inverse-dictionary gets flipped-file-notation given flipped-column-notation.
    flipped_cols_to_files = {v: k for k, v in flipped_files_to_cols.items()}

    def __init__(self, start_square, end_square, b,
                 is_pawn_promotion=False, is_en_passant=False, is_castling=False):
        self.board = b
        self.start_r = start_square[0]
        self.start_c = start_square[1]
        self.end_r = end_square[0]
        self.end_c = end_square[1]
        self.piece_moved = self.board[self.start_r][self.start_c]
        self.piece_captured = self.board[self.end_r][self.end_c]

        ## Defining some BOOLEAN FIELDS to handle for SPECIAL MOVES, viz:
        ##  (a) pawn-promotion;
        self.is_pawn_promotion = is_pawn_promotion
        ##  (b) en-passant;
        self.is_en_passant = is_en_passant
        if self.is_en_passant:
            self.piece_captured = "bP" if self.piece_moved == "wP" else "wP"
        ##  and (c) castling.
        self.is_castling = is_castling

        ## Unique identifier for every possible move in the game.
        ##  4-digit integer, each digit of which can be 0 through 7.
        ##  Therefore, min(self.move_id) = 0000; max(self.move_id) = 7777.
        self.move_id = int((self.start_r * 1e3) + (self.start_c * 1e2) + (self.end_r * 1e1) + (self.end_c * 1e0))

    def __eq__(self, other):
        """
           Overriding the (double) "equals" sign method.
            Two moves are equal when they share the same start- and end-squares.
        """
        if isinstance(other, Move):
            return self.move_id == other.move_id

        return False

    def __str__(self):
        """
           Returns a human-readable string of the move, e.g., "Nf3 --> g1" style text for the console.
        """
        piece_moved = self.piece_moved[1] if self.piece_moved[1] != "P" else " "
        move_type = " --> " if self.piece_captured[1] == "-" else "  x  "
        start_rank = Move.rows_to_ranks[self.start_r]
        start_file = Move.cols_to_files[self.start_c]
        end_rank = Move.rows_to_ranks[self.end_r]
        end_file = Move.cols_to_files[self.end_c]

        return str(f"{piece_moved}{start_file}{start_rank}{move_type}{end_file}{end_rank}")

    def get_rank_file(self, r, c):
        """
           Get rank-file notation given row-column notation.
        """
        return self.cols_to_files[c] + self.rows_to_ranks[r]

    def get_algebraic_notation(self, gs: 'GameState', vm_list: list):
        """
           Returns the "algebraic chess notation" for this move:
            e.g., Nf3, exd5, Rad1, R1d4, Qxe7+, Bxf7#, e8=Q, etc.

           The variable "pgn" stands for "Portable Game Notation"; this will be the return-string.
        """
        ## Handling for CASTLE-MOVES:
        if self.is_castling:
            pgn = "O-O" if (self.end_c - self.start_c == 2) else "O-O-O"

        ## Handling for PAWN-MOVES:
        elif self.piece_moved[1] == "P":

            ## Capture (including en-passant):
            if self.piece_captured != "--":
                pgn = f"{Move.cols_to_files[self.start_c]}x{self.get_rank_file(self.end_r, self.end_c)}"

            ## "Quiet" advance:
            else:
                pgn = self.get_rank_file(self.end_r, self.end_c)

            ## Pawn-promotion suffix, e.g., "e8=Q" or "exd8=N".
            if self.is_pawn_promotion:
                pgn += f"={gs.desired_promo_piece}"

        ## Handling for PIECE-MOVES:
        else:
            piece_type = self.piece_moved[1]

            ## Disambiguation: find other pieces of the same color/type that can reach the end-square!
            ambiguous = [
                m for m in vm_list
                    if (m.move_id != self.move_id)
                       and (m.piece_moved == self.piece_moved)
                       and (m.end_r == self.end_r)
                       and (m.end_c == self.end_c)
            ]

            disambiguation = ""
            if ambiguous:
                same_file = any(m.start_c == self.start_c for m in ambiguous)
                same_rank = any(m.start_r == self.start_r for m in ambiguous)

                if not same_file:
                    disambiguation = Move.cols_to_files[self.start_c]
                elif not same_rank:
                    disambiguation = Move.rows_to_ranks[self.start_r]
                else:
                    disambiguation = ((Move.cols_to_files[self.start_c])
                                      + (Move.rows_to_ranks[self.start_r]))

            capture = "x" if (not self.piece_captured == "--") else ""
            pgn = f"{piece_type}{disambiguation}{capture}{self.get_rank_file(self.end_r, self.end_c)}"

        ## Adding suffices for check ("+") and checkmate ("#").
        ##  Temporarily make a move, inspect the resultant position, then undo.
        gs.make_move(self)
        in_check, _, _ = gs.search_for_pins_and_checks()
        if in_check:
            if len(gs.get_all_valid_moves()) == 0:
                pgn += "#"
            else:
                pgn += "+"
        gs.undo_move()

        return pgn


class GameState:

    def __init__(self):
        """
           Starting configuration of the chess board, viewed from white's perspective, as an 8x8 2D list.
            1st char is COLOR: 'b' or 'w'.
            2nd   "   " TYPE:  'P', 'N', 'B', 'R', 'Q', or 'K'.
            NOTE: an EMPTY SPACE is denoted by the string "--".
        """
        self.white_to_move = True
        self.move_log = []
        self.flipped = False

        ## Directions different types of pieces can move.
        self.knight_dirs = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
        self.bishop_dirs = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        self.rook_dirs = [(-1, 0), (0, -1), (1, 0), (0, 1)]
        self.king_dirs = [(-1, 0), (0, -1), (1, 0), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
        self.queen_dirs = self.king_dirs[:]

        self.move_functions = {
            "P": self.get_pawn_moves,
            "N": self.get_knight_moves,
            "B": self.get_bishop_moves,
            "R": self.get_rook_moves,
            "Q": self.get_queen_moves,
            "K": self.get_king_moves
        }

        self.board = [
            ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"],
            ["bP", "bP", "bP", "bP", "bP", "bP", "bP", "bP"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["wP", "wP", "wP", "wP", "wP", "wP", "wP", "wP"],
            ["wR", "wN", "wB", "wQ", "wK", "wB", "wN", "wR"]
        ]

        self.white_king_location = (7, 4)
        self.black_king_location = (0, 4)

        self.current_player_is_in_check = False
        self.checks = []
        self.pins = []

        ## Game-ending conditions.
        self.checkmate = False
        self.stalemate = False
        ## True when the stalemate flag is due to insufficient material (a draw, not a stalemate).
        self.insufficient_material = False

        ## Resignations.
        self.resigned = False
        self.resigned_message = ""

        ## Draws by agreement.
        self.draw_pending = False
        self.draw_offered = False
        self.draw_offered_by_white = None
        self.draw_agreed = False
        self.draw_message = ""

        ## If an en-passant capture is possible, this is the target-square (the square the pawn passed over).
        self.en_passant_possible = ()

        ## The piece a pawn promotes into. "Sticky" until changed.
        self.desired_promo_piece = "Q"

    def flip(self):
        """
           Flips the game perspective from White to Black and vice versa.
        """
        self.flipped = not self.flipped

    def get_move_text(self, m: Move, vm_list: list) -> str:
        """
           Returns the PGN-text to be printed on the console after a move is made.
            MUST be called BEFORE make_move(m), because the move-number is based on the current length of move_log.
        """
        move_index = len(self.move_log)
        move_number = (move_index // 2) + 1
        pgn = m.get_algebraic_notation(gs=self, vm_list=vm_list)

        if not (move_index % 2):
            return f"{move_number}. {pgn}"
        else:
            return f"   ... {pgn}"

    def make_move(self, m: Move):
        """
           Given a move, make that move. Handles en-passant, castling (moving the Rook too), and pawn-promotion.
        """
        self.board[m.start_r][m.start_c] = "--"
        self.board[m.end_r][m.end_c] = m.piece_moved
        self.move_log.append(m)
        self.white_to_move = not self.white_to_move

        if m.piece_moved == "wK":
            self.white_king_location = (m.end_r, m.end_c)
        elif m.piece_moved == "bK":
            self.black_king_location = (m.end_r, m.end_c)

        ## En-passant: the captured pawn is NOT on the end-square; remove it.
        if m.is_en_passant:
            self.board[m.start_r][m.end_c] = "--"

        ## A pawn that advanced two squares leaves an en-passant target behind it.
        if (m.piece_moved[1] == "P") and (abs(m.start_r - m.end_r) == 2):
            self.en_passant_possible = ((m.start_r + m.end_r) // 2, m.end_c)
        else:
            self.en_passant_possible = ()

        ## CASTLING: the King has already moved; now relocate the Rook.
        if m.is_castling:
            if m.end_c == 6:
                rook_start_c, rook_end_c = 7, 5
            else:
                rook_start_c, rook_end_c = 0, 3
            self.board[m.start_r][rook_end_c] = m.piece_moved[0] + "R"
            self.board[m.start_r][rook_start_c] = "--"

        ## PAWN-PROMOTION: the pawn is replaced by the chosen piece (same color).
        if m.is_pawn_promotion:
            self.board[m.end_r][m.end_c] = m.piece_moved[0] + self.desired_promo_piece

    def undo_move(self):
        """
           Undoes the most-recent move made. Handles en-passant and castling (returning the Rook too).
        """
        if len(self.move_log) == 0:
            return

        m = self.move_log.pop()
        self.board[m.start_r][m.start_c] = m.piece_moved
        self.board[m.end_r][m.end_c] = m.piece_captured

        ## En-passant: the captured pawn goes back to its own square, NOT the end-square.
        if m.is_en_passant:
            self.board[m.end_r][m.end_c] = "--"
            self.board[m.start_r][m.end_c] = m.piece_captured

        ## CASTLING: send the Rook back to its corner.
        if m.is_castling:
            if m.end_c == 6:
                self.board[m.start_r][7] = m.piece_moved[0] + "R"
                self.board[m.start_r][5] = "--"
            else:
                self.board[m.start_r][0] = m.piece_moved[0] + "R"
                self.board[m.start_r][3] = "--"

        self.white_to_move = not self.white_to_move

        if m.piece_moved == "wK":
            self.white_king_location = (m.start_r, m.start_c)
        elif m.piece_moved == "bK":
            self.black_king_location = (m.start_r, m.start_c)

        ## Clear the game-ending flags; they are recomputed by get_all_valid_moves().
        self.checkmate = False
        self.stalemate = False
        self.insufficient_material = False

        ## Recompute the en-passant target from the NEW most-recent move.
        self.en_passant_possible = ()
        if len(self.move_log) > 0:
            last = self.move_log[-1]
            if (last.piece_moved[1] == "P") and (abs(last.start_r - last.end_r) == 2):
                self.en_passant_possible = ((last.start_r + last.end_r) // 2, last.end_c)

    def search_for_pins_and_checks(self):
        """
           Searches the board for possible pins and checks.
            Returns (bool) current_player_is_in_check; (list) pins; (list) checks.
        """
        current_player_is_in_check = False
        pins = []
        checks = []

        if self.white_to_move:
            enemy_color = "b"
            ally_color = "w"
            king_r = self.white_king_location[0]
            king_c = self.white_king_location[1]
        else:
            enemy_color = "w"
            ally_color = "b"
            king_r = self.black_king_location[0]
            king_c = self.black_king_location[1]

        ## Starting from the King, search outwards along self.king_dirs for attacking pieces.
        for j in range(len(self.king_dirs)):
            dir_j = self.king_dirs[j]
            possible_pin = ()

            for dist_j in range(1, 8):
                test_r = king_r + dir_j[0] * dist_j
                test_c = king_c + dir_j[1] * dist_j

                if (0 <= test_r < 8) and (0 <= test_c < 8):
                    test_piece = self.board[test_r][test_c]

                    if test_piece[0] == ally_color and test_piece[1] != "K":

                        ## The FIRST allied-piece in this direction could possibly be PINNED.
                        if possible_pin == ():
                            possible_pin = (test_r, test_c, dir_j[0], dir_j[1])

                        ## A SECOND allied-piece blocks any pin in this direction; stop searching.
                        else:
                            break

                    elif test_piece[0] == enemy_color:
                        piece_type = test_piece[1]

                        ## (1) Enemy ROOK orthogonal to King; (2) enemy BISHOP diagonal to King;
                        ## (3) enemy PAWN one square diagonally away; (4) enemy QUEEN any direction;
                        ## (5) enemy KING one square away.
                        if (((0 <= j <= 3) and (piece_type == "R"))
                                or ((4 <= j <= 7) and (piece_type == "B"))
                                or (dist_j == 1 and piece_type == "P"
                                    and (((enemy_color == "w") and (6 <= j <= 7))
                                         or ((enemy_color == "b") and (4 <= j <= 5))))
                                or (piece_type == "Q")
                                or (dist_j == 1 and piece_type == "K")):

                            if possible_pin == ():
                                current_player_is_in_check = True
                                checks.append((test_r, test_c, dir_j[0], dir_j[1]))
                                break

                            else:
                                pins.append(possible_pin)
                                break

                        else:
                            break

                else:
                    break

        ## KNIGHT-CHECKS cannot be blocked or pinned.
        for dir_j in self.knight_dirs:
            end_r = king_r + dir_j[0]
            end_c = king_c + dir_j[1]

            if (0 <= end_r < 8) and (0 <= end_c < 8):
                end_piece = self.board[end_r][end_c]

                if (end_piece[0] == enemy_color) and (end_piece[1] == "N"):
                    current_player_is_in_check = True
                    checks.append((end_r, end_c, dir_j[0], dir_j[1]))

        return current_player_is_in_check, pins, checks

    def leaves_mover_in_check(self, m: Move) -> bool:
        """
           Plays the move, tests whether the MOVER's King is attacked, then takes the move back.
            Returns True if the move would leave the mover's King in check (i.e., the move is ILLEGAL).
        """
        mover_is_white = self.white_to_move
        self.make_move(m)
        self.white_to_move = mover_is_white  ## Temporarily face the MOVER, so the search checks his/her King.
        in_check, _, _ = self.search_for_pins_and_checks()
        self.white_to_move = not mover_is_white  ## Restore the post-move state so undo_move() flips it correctly.
        self.undo_move()
        return in_check

    def search_for_material_stalemate(self):
        """
           Searches for a draw based on insufficient material: neither side can force a checkmate.

           This is true in these cases:
            (a) K vs. K;
            (b) K + ONE minor piece (N or B) vs. K;
            (c) K + TWO N (same side) vs. K;
            (d) K + any number of Bishops vs. K + any number of Bishops, where ALL Bishops
                 stand on squares of the SAME color.

           NOTE: K + N + B vs. K is NOT an automatic draw; checkmate is possible.
        """
        active_pieces = []
        bishop_parity = []

        for r in range(len(self.board)):
            for c in range(len(self.board[r])):
                sq = self.board[r][c]

                if not ((sq[1] == "K") or (sq == "--")):
                    active_pieces.append(sq)

                    if sq[1] == "B":
                        bishop_parity.append((r + c) % 2)

        num_active_pieces = len(active_pieces)

        ## CASE (a): no active pieces (two lone Kings).
        if num_active_pieces == 0:
            return True

        ## CASE (b): a single minor piece.
        if num_active_pieces == 1:
            return active_pieces[0][1] in ("N", "B")

        ## CASE (c): two Knights of the same side.
        if num_active_pieces == 2 and (all(j == "wN" for j in active_pieces)
                                       or all(j == "bN" for j in active_pieces)):
            return True

        ## CASE (d): only Bishops remain, and all of them share one square color.
        ##  (Any number of Bishops, on either or both sides.)
        if all(j[1] == "B" for j in active_pieces) and len(set(bishop_parity)) == 1:
            return True

        return False

    def get_all_valid_moves(self):
        """
           Gets all LEGAL moves for the side to move.
            Pseudo-legal moves are generated first; any move that leaves the mover's King in check is discarded.
            After a resignation or an agreed draw, no moves are legal.
        """
        self.current_player_is_in_check, self.pins, self.checks = self.search_for_pins_and_checks()

        moves = self.get_all_possible_moves()

        for j in range(len(moves) - 1, -1, -1):
            if self.leaves_mover_in_check(moves[j]):
                del moves[j]

        ## Checkmate / stalemate.
        if len(moves) == 0:
            self.checkmate = self.current_player_is_in_check
            self.stalemate = not self.current_player_is_in_check
        else:
            self.checkmate = False
            self.stalemate = False

        ## Insufficient material is a draw, but only when the game is not already a checkmate.
        self.insufficient_material = False
        if (not self.checkmate) and self.search_for_material_stalemate():
            self.stalemate = True
            self.insufficient_material = True

        ## No moves once the game is over by stalemate, draw, or resignation.
        if self.stalemate or self.resigned or self.draw_agreed:
            moves = []

        return moves

    def get_all_possible_moves(self):
        """
           Gets all possible moves for each piece regardless of checks and pins.
        """
        moves = []

        for r in range(len(self.board)):
            for c in range(len(self.board[r])):
                piece_color = self.board[r][c][0]

                if (self.white_to_move and piece_color == 'w') or (not self.white_to_move and piece_color == 'b'):
                    piece_type = self.board[r][c][1]
                    self.move_functions[piece_type](r, c, moves)

        return moves

    def get_pawn_moves(self, r: int, c: int, moves: list):
        """
           Returns all valid moves for a PAWN at location (r, c).
        """
        piece_pinned = False
        pin_direction = ()

        for pin in self.pins:
            if (pin[0] == r) and (pin[1] == c):
                piece_pinned = True
                pin_direction = (pin[2], pin[3])
                break

        if self.white_to_move:
            move_amount: int = -1
            start_r: int = 6
            enemy_c: str = 'b'
            promo_r: int = 0
        else:
            move_amount: int = 1
            start_r: int = 1
            enemy_c: str = 'w'
            promo_r: int = 7

        promotes = (r + move_amount) == promo_r

        ##### ADVANCE #####
        if self.board[r + move_amount][c] == '--':

            if (not piece_pinned) or (pin_direction == (move_amount, 0)):
                moves.append(Move(start_square=(r, c), end_square=(r + move_amount, c), b=self.board,
                                  is_pawn_promotion=promotes))

                if (r == start_r) and (self.board[r + (2 * move_amount)][c] == '--'):
                    moves.append(Move(start_square=(r, c), end_square=(r + (2 * move_amount), c), b=self.board))

        ##### CAPTURE #####
        if c - 1 >= 0:
            if self.board[r + move_amount][c - 1][0] == enemy_c:
                if (not piece_pinned) or (pin_direction == (move_amount, -1)):
                    moves.append(Move(start_square=(r, c), end_square=(r + move_amount, c - 1), b=self.board,
                                      is_pawn_promotion=promotes))

        if c + 1 <= len(self.board) - 1:
            if self.board[r + move_amount][c + 1][0] == enemy_c:
                if (not piece_pinned) or (pin_direction == (move_amount, 1)):
                    moves.append(Move(start_square=(r, c), end_square=(r + move_amount, c + 1), b=self.board,
                                      is_pawn_promotion=promotes))

        ##### EN PASSANT #####
        ##  Valid only if the en-passant target is diagonally ahead of this pawn AND the enemy pawn that
        ##   double-advanced is actually sitting beside this pawn (on this pawn's row). This check is what
        ##   prevents "phantom" en-passant captures after a turn has been switched by a draw offer.
        ##  Pin legality is verified later by get_all_valid_moves().
        if self.en_passant_possible != ():
            ep_r, ep_c = self.en_passant_possible
            if (ep_r == r + move_amount) and (abs(ep_c - c) == 1):
                if (self.board[r][ep_c] == enemy_c + "P") and (self.board[ep_r][ep_c] == "--"):
                    moves.append(Move(start_square=(r, c), end_square=(ep_r, ep_c), b=self.board,
                                      is_en_passant=True))

    def get_knight_moves(self, r: int, c: int, moves):
        """
           Returns all valid moves for a KNIGHT at location (r, c).
        """
        piece_pinned = False

        for pin in self.pins:
            if (pin[0] == r) and (pin[1] == c):
                piece_pinned = True
                break

        ally_c = 'w' if self.white_to_move else 'b'

        for dir_j in self.knight_dirs:
            end_r = r + dir_j[0]
            end_c = c + dir_j[1]

            if (0 <= end_r < 8) and (0 <= end_c < 8):
                if not piece_pinned:
                    end_piece = self.board[end_r][end_c]

                    if not (end_piece[0] == ally_c):
                        moves.append(Move(start_square=(r, c), end_square=(end_r, end_c), b=self.board))

    def get_bishop_moves(self, r: int, c: int, moves):
        """
           Returns all valid moves for a BISHOP at location (r, c).
        """
        self._add_sliding_moves(r, c, moves, self.bishop_dirs)

    def get_rook_moves(self, r: int, c: int, moves):
        """
           Returns all valid moves for a ROOK at location (r, c).
        """
        self._add_sliding_moves(r, c, moves, self.rook_dirs)

    def get_queen_moves(self, r: int, c: int, moves):
        """
           Returns all valid moves for a QUEEN at location (r, c).
        """
        self._add_sliding_moves(r, c, moves, self.queen_dirs)

    def _add_sliding_moves(self, r: int, c: int, moves, directions):
        """
           Shared logic for BISHOP, ROOK, and QUEEN moves: slide along each direction until blocked,
            respecting pins (a pinned piece may only move along the pin-line).
        """
        piece_pinned = False
        pin_direction = ()

        for pin in self.pins:
            if (pin[0] == r) and (pin[1] == c):
                piece_pinned = True
                pin_direction = (pin[2], pin[3])
                break

        enemy_c = 'b' if self.white_to_move else 'w'

        for dir_j in directions:
            for dist_j in range(1, 8):
                end_r = r + dir_j[0] * dist_j
                end_c = c + dir_j[1] * dist_j

                if (0 <= end_r < 8) and (0 <= end_c < 8):

                    if (not piece_pinned) or (pin_direction == dir_j) or (pin_direction == (-dir_j[0], -dir_j[1])):
                        end_piece = self.board[end_r][end_c]

                        if end_piece == '--':
                            moves.append(Move(start_square=(r, c), end_square=(end_r, end_c), b=self.board))

                        elif end_piece[0] == enemy_c:
                            moves.append(Move(start_square=(r, c), end_square=(end_r, end_c), b=self.board))
                            break

                        else:
                            break

                else:
                    break

    def get_king_moves(self, r: int, c: int, moves):
        """
           Returns all valid moves for a KING at location (r, c), including castling.
        """
        ally_c = 'w' if self.white_to_move else 'b'

        ## Temporarily remove the King so checks along its own line are not "blocked" by it.
        self.board[r][c] = "--"

        for dir_j in self.king_dirs:
            end_r = r + dir_j[0]
            end_c = c + dir_j[1]

            if (0 <= end_r < 8) and (0 <= end_c < 8):
                end_piece = self.board[end_r][end_c]

                if not (end_piece[0] == ally_c):

                    if ally_c == "w":
                        self.white_king_location = (end_r, end_c)
                    else:
                        self.black_king_location = (end_r, end_c)

                    current_player_is_in_check, _, _ = self.search_for_pins_and_checks()

                    if not current_player_is_in_check:
                        self.board[r][c] = ally_c + "K"
                        moves.append(Move(start_square=(r, c), end_square=(end_r, end_c), b=self.board))
                        self.board[r][c] = "--"

        ## Restore the King to its square and its location-tracking attributes.
        self.board[r][c] = ally_c + "K"

        if ally_c == "w":
            self.white_king_location = (r, c)
        else:
            self.black_king_location = (r, c)

        self.get_castle_moves(r, c, moves)

    def get_castling_rights(self):
        """
           Returns a dict of the four castling rights: "wK", "wQ", "bK", "bQ" (True = still allowed).
            Derived from move_log, so undoing a move restores the rights automatically.
        """
        rights = {"wK": True, "wQ": True, "bK": True, "bQ": True}

        for m in self.move_log:
            if m.piece_moved == "wK":
                rights["wK"] = rights["wQ"] = False
            elif m.piece_moved == "bK":
                rights["bK"] = rights["bQ"] = False

            elif m.piece_moved == "wR":
                if (m.start_r, m.start_c) == (7, 7):
                    rights["wK"] = False
                elif (m.start_r, m.start_c) == (7, 0):
                    rights["wQ"] = False
            elif m.piece_moved == "bR":
                if (m.start_r, m.start_c) == (0, 7):
                    rights["bK"] = False
                elif (m.start_r, m.start_c) == (0, 0):
                    rights["bQ"] = False

            if m.piece_captured == "wR":
                if (m.end_r, m.end_c) == (7, 7):
                    rights["wK"] = False
                elif (m.end_r, m.end_c) == (7, 0):
                    rights["wQ"] = False
            elif m.piece_captured == "bR":
                if (m.end_r, m.end_c) == (0, 7):
                    rights["bK"] = False
                elif (m.end_r, m.end_c) == (0, 0):
                    rights["bQ"] = False

        return rights

    def square_is_attacked(self, r: int, c: int) -> bool:
        """
           Returns True if the square (r, c) is attacked by the OPPONENT of the side to move.
            Temporarily relocates the mover's King to (r, c) so the search tests that square; then restores everything.
        """
        ally_is_white = self.white_to_move
        if ally_is_white:
            king_r, king_c = self.white_king_location
            king_piece = "wK"
        else:
            king_r, king_c = self.black_king_location
            king_piece = "bK"

        self.board[king_r][king_c] = "--"
        if ally_is_white:
            self.white_king_location = (r, c)
        else:
            self.black_king_location = (r, c)

        attacked, _, _ = self.search_for_pins_and_checks()

        self.board[king_r][king_c] = king_piece
        if ally_is_white:
            self.white_king_location = (king_r, king_c)
        else:
            self.black_king_location = (king_r, king_c)

        return attacked

    def get_castle_moves(self, r: int, c: int, moves):
        """
           Appends the legal CASTLING moves for the side to move. Assumes the King is currently on (r, c).
            Castling requires: (a) the right is intact; (b) the King is on its home square and not in check;
            (c) every square between King and Rook is empty; (d) the King's path (and landing square) is not attacked.
        """
        ally_is_white = self.white_to_move
        color = 'w' if ally_is_white else 'b'
        home_r = 7 if ally_is_white else 0

        if (r, c) != (home_r, 4):
            return
        in_check, _, _ = self.search_for_pins_and_checks()
        if in_check:
            return

        rights = self.get_castling_rights()

        ## KING-side: f and g must be empty and safe; the Rook sits on h.
        if rights[color + "K"] and self.board[home_r][7] == color + "R":
            if self.board[home_r][5] == "--" and self.board[home_r][6] == "--":
                if not self.square_is_attacked(home_r, 5) and not self.square_is_attacked(home_r, 6):
                    moves.append(Move(start_square=(r, c), end_square=(home_r, 6), b=self.board, is_castling=True))

        ## QUEEN-side: b, c, and d must be empty; only c and d must be safe.
        if rights[color + "Q"] and self.board[home_r][0] == color + "R":
            if (self.board[home_r][1] == "--" and self.board[home_r][2] == "--"
                    and self.board[home_r][3] == "--"):
                if not self.square_is_attacked(home_r, 3) and not self.square_is_attacked(home_r, 2):
                    moves.append(Move(start_square=(r, c), end_square=(home_r, 2), b=self.board, is_castling=True))

## E.O.F.
