import math
import chess
from panda3d.core import CollisionRay, CollisionNode, CollisionTraverser, CollisionHandlerQueue, BitMask32

class InputController:
    def __init__(self, app):
        self.app = app
        self.selected_square = None
        self.rotating = False
        self.last_mx, self.last_my = 0, 0

    def on_mousedown(self):
        self.rotating = True
        p = self.app.win.getPointer(0)
        self.last_mx, self.last_my = p.getX(), p.getY()

    def on_mouseup(self):
        self.rotating = False
        self.pick_square()

    def pick_square(self):
        if not self.app.mouseWatcherNode.hasMouse(): return
        
        # 1. Raycast to find the 3D point on the board
        mpos = self.app.mouseWatcherNode.getMouse()
        ray = CollisionRay()
        ray.setFromLens(self.app.camNode, mpos.x, mpos.y)
        cn = CollisionNode('ray')
        cn.addSolid(ray)
        cn.setFromCollideMask(BitMask32.bit(1))
        cnp = self.app.camera.attachNewNode(cn)
        
        trav = CollisionTraverser()
        queue = CollisionHandlerQueue()
        trav.addCollider(cnp, queue)
        trav.traverse(self.app.render)
        
        if queue.getNumEntries() > 0:
            queue.sortEntries()
            pt = queue.getEntry(0).getSurfacePoint(self.app.render)
            
            # 2. Convert 3D X/Y to Grid Columns (0-7)
            # grid_c is the VISUAL column (what your eye sees)
            grid_c = int((pt.x - self.app.board_min.x) / self.app.square_size)
            grid_r = int((pt.y - self.app.board_min.y) / self.app.square_size)
            grid_c, grid_r = max(0, min(7, grid_c)), max(0, min(7, grid_r))
            
            # --- THE CRITICAL FIX ---
            # We must mirror the column to match BoardView's display_file = 7 - c
            logic_c = 7 - grid_c
            logic_r = grid_r 
            
            target_sq_idx = chess.square(logic_c, logic_r)
            piece_at_target = self.app.game.board.piece_at(target_sq_idx)

            # 3. Handle Selection vs. Movement
            if self.selected_square is not None:
                sel_r, sel_visual_c = self.selected_square
                
                # If clicking the same visual square, deselect
                if (grid_r, grid_c) == (sel_r, sel_visual_c):
                    self.selected_square = None
                    self.app.view.clear_highlights()
                else:
                    # Attempt the move using Logic Coordinates
                    # Your move_piece expects (rank, file)
                    result = self.app.game.move_piece((sel_r, 7 - sel_visual_c), (logic_r, logic_c))
                    
                    if result == "PROMOTION_REQUIRED":
                        self.app.show_promotion_menu((sel_r, 7 - sel_visual_c), (logic_r, logic_c))
                        self.selected_square = None
                        self.app.view.clear_highlights()
                    elif result is True:
                        self.selected_square = None
                        self.app.view.clear_highlights()
                        self.app.handle_move_finished()
                    else:
                        # If move failed, check if clicking another of your own pieces
                        if piece_at_target and piece_at_target.color == self.app.game.board.turn:
                            self.selected_square = (grid_r, grid_c)
                            self.app.view.highlight_moves(grid_r, grid_c)
            else:
                # Select a piece if it's your turn
                if piece_at_target and piece_at_target.color == self.app.game.board.turn:
                    self.selected_square = (grid_r, grid_c)
                    self.app.view.highlight_moves(grid_r, grid_c)

        cnp.removeNode()

    def update_camera(self, task):
        if self.rotating:
            p = self.app.win.getPointer(0)
            self.app.heading -= (p.getX() - self.last_mx) * 0.2
            self.app.pitch = max(15, min(75, self.app.pitch + (p.getY() - self.last_my) * 0.2))
            self.last_mx, self.last_my = p.getX(), p.getY()
        h, pr = math.radians(self.app.heading), math.radians(self.app.pitch)
        d = self.app.distance
        self.app.camera.setPos(d * math.cos(pr) * math.sin(h), -d * math.cos(pr) * math.cos(h), d * math.sin(pr))
        self.app.camera.lookAt(0, 0, 0)
        return task.cont