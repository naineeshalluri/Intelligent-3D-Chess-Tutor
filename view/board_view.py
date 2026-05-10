import chess
from panda3d.core import TransparencyAttrib, CardMaker

class BoardView:
    def __init__(self, app):
        self.app = app
        self.piece_nodes = {}
        self.highlight_nodes = []

    def refresh(self):
        for node in self.piece_nodes.values():
            node.removeNode()
        self.piece_nodes.clear()
        self.clear_highlights()

        piece_scale = self.app.square_size * 18
        z_pos = self.app.board_max.z + 0.01

        for sq in chess.SQUARES:
            piece = self.app.game.board.piece_at(sq)
            if piece:
                r = chess.square_rank(sq)
                c = chess.square_file(sq)

                # Mirror 'c' so the Queen is on the correct square visually
                display_rank = r
                display_file = 7 - c 

                color = "White" if piece.color == chess.WHITE else "Black"
                name = chess.piece_name(piece.piece_type).capitalize()

                model = self.app.loader.loadModel(f"{color}{name}.glb")
                model.reparentTo(self.app.render)
                model.setScale(piece_scale)

                x = self.app.board_min.x + (display_file + 0.5) * self.app.square_size
                y = self.app.board_min.y + (display_rank + 0.5) * self.app.square_size

                model.setPos(x, y, z_pos)
                self.piece_nodes[(display_rank, display_file)] = model

    def highlight_moves(self, r, c):
        self.clear_highlights()
        
        # Mirror the visual 'c' back to chess logic '7 - c'
        logic_c = 7 - c
        from_sq = chess.square(logic_c, r)

        for move in self.app.game.board.legal_moves:
            if move.from_square == from_sq:
                tr = chess.square_rank(move.to_square)
                tc = chess.square_file(move.to_square)

                # Mirror the target for display
                display_tc = 7 - tc

                cm = CardMaker("highlight")
                # Scale highlight to 95% of square size for a clean look
                s = self.app.square_size * 0.95
                cm.setFrame(-s/2, s/2, -s/2, s/2)

                card = self.app.render.attachNewNode(cm.generate())
                card.setTransparency(TransparencyAttrib.MAlpha)
                card.setColor(0, 1, 0, 0.4) # Semi-transparent green

                hx = self.app.board_min.x + (display_tc + 0.5) * self.app.square_size
                hy = self.app.board_min.y + (tr + 0.5) * self.app.square_size

                # Position 0.02 units above the board surface
                card.setPos(hx, hy, self.app.board_max.z + 0.02)
                
                # --- THE FIX FOR FLAT HIGHLIGHTS ---
                # This rotates the "Pitch" -90 degrees to lay it flat on the board
                card.setP(-90) 

                self.highlight_nodes.append(card)

    def clear_highlights(self):
        for h in self.highlight_nodes:
            h.removeNode()
        self.highlight_nodes.clear()

    def clear_all_pieces(self):
        """Removes all 3D piece models and highlights from the scene."""
        for node in self.piece_nodes.values():
            node.removeNode()
        self.piece_nodes.clear()
        self.clear_highlights()

    