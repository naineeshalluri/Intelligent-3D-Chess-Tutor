import os
import chess
import chess.engine
from google import genai
from google.genai import types
class ChessGame:
    def __init__(self):
        self.board = chess.Board()
        self.redo_stack = []
        self.ai_mode = False
        self.ai_level = 0  # Default to easiest level for beginners

        # --- Stockfish setup ---
        current_dir = os.path.dirname(os.path.abspath(__file__)) 
        project_root = os.path.dirname(current_dir) 
        engine_path = os.path.join(project_root, "stockfish", "stockfish-windows-x86-64-avx2.exe")
        
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(engine_path)
            # Initialize with Beginner settings
            self.set_ai_level(0)
            print("Stockfish connected: Beginner Mode Active")
        except Exception as e:
            print(f"Error starting Stockfish: {e}")
            self.engine = None
                
    def set_ai_level(self, level):
        """Sets the AI's play strength (0 is easiest, 20 is Pro)."""
        self.ai_level = level
        if self.engine:
            # Skill Level 0 makes Stockfish play intentionally weak moves
            self.engine.configure({"Skill Level": self.ai_level})
            # Also reduce internal memory usage to slow its calculation
            self.engine.configure({"Hash": 16})

    def get_ai_move_with_analysis(self):
        """Gets a move from the AI with a strict time limit to keep it easy."""
        if self.engine and not self.board.is_game_over():
            # For beginners (Level 0), we give the AI very little time (0.1s)
            # This prevents it from finding 'perfect' moves.
            think_time = 0.1 if self.ai_level < 5 else 0.5
            result = self.engine.play(self.board, chess.engine.Limit(time=think_time))
            return result.move
        return None

    # Fix in game_logic/chess_game.py
    def move_piece(self, start, end, promotion=None):
        # 1. Logic Coordinates
        from_sq = chess.square(start[1], start[0])
        to_sq = chess.square(end[1], end[0])
        
        # 2. CREATE MOVE IMMEDIATELY (Fixes UnboundLocalError)
        move = chess.Move(from_sq, to_sq, promotion=promotion)
        
        # 3. PROMOTION CHECK
        piece = self.board.piece_at(from_sq)
        if piece and piece.piece_type == chess.PAWN:
            if (piece.color == chess.WHITE and chess.square_rank(to_sq) == 7) or \
               (piece.color == chess.BLACK and chess.square_rank(to_sq) == 0):
                if promotion is None:
                    return "PROMOTION_REQUIRED"

        # 4. LEGALITY CHECK
        if move in self.board.legal_moves:
            self.board.push(move)
            self.redo_stack.clear()
            return True
        return False

    def get_status_text(self):
        if self.board.is_checkmate():
            return f"CHECKMATE! {'Black' if self.board.turn == chess.WHITE else 'White'} Wins!"
        turn = "White" if self.board.turn == chess.WHITE else "Black"
        return f"{turn}'s Turn - CHECK!" if self.board.is_check() else f"{turn}'s Turn"

    def undo(self):
        if self.board.move_stack:
            self.redo_stack.append(self.board.pop())
            return True
        return False

    def redo(self):
        if self.redo_stack:
            self.board.push(self.redo_stack.pop())
            return True
        return False
    




    def get_detailed_explanation(self):
        # 1. Initialize Gemini with your API key
        client = genai.Client(api_key="AIzaSyBnUi0T43Oah81g7RCo2rER4D1Kcp3oyjM")
        
        # 2. Get board data
        last_move = self.board.peek() if self.board.move_stack else "Start of game"
        fen = self.board.fen()
        
        # 3. CREATE THE BRAIN (System Instruction)
        # This tells Gemini it's allowed to talk about traps, psychology, and sacrifices.
        config = types.GenerateContentConfig(
            system_instruction="""
            You are a legendary chess grandmaster and a funny coach for a 10-year-old boy.
            Your job is to explain the SECRET PLAN behind every move.
            - If it's a sacrifice, get excited! Explain why giving a piece away is a genius trap.
            - Talk about psychology: Is the opponent scared? Are we being sneaky?
            - Explain the 'Why' of the endgame (like promoting pawns to Queens).
            - Use 10-year-old language (ninjas, superheroes, castle battles).
            - Never be boring or just list coordinates. 
            - Keep it to 3 exciting sentences max.
            """
        )

        # 4. Ask Gemini for the analysis
        prompt = f"The board is {fen}. The move I just made is {last_move}. Why did I do this?"

        try:
            response = client.models.generate_content(
                model="gemini-3-flash-preview", # Using the latest model from your photo
                config=config,
                contents=prompt
            )
            return response.text
        except Exception as e:
            print(f"Error: {e}")
            return "I'm setting up a secret ninja ambush! Just you wait!"


    def __del__(self):
        if hasattr(self, 'engine') and self.engine:
            self.engine.quit()

    