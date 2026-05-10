import os
import sys
import chess
import math
from panda3d.core import Filename, getModelPath, AmbientLight, DirectionalLight, TextNode, BitMask32
from direct.showbase.ShowBase import ShowBase
from direct.gui.DirectGui import DirectButton, OnscreenText, DirectFrame

from game_logic.chess_game import ChessGame
from view.board_view import BoardView
from input.input_controller import InputController

class ChessApp(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
        
        # 1. Setup Model Paths
        base_dir = os.path.dirname(os.path.abspath(__file__))
        getModelPath().appendDirectory(Filename.fromOsSpecific(os.path.join(base_dir, "models")))

        # 2. Initialize Core Systems
        self.game = ChessGame()
        self.view = BoardView(self)
        self.input_ctrl = InputController(self)
        
        # 3. Camera & State Settings
        self.distance, self.heading, self.pitch = 45, 45, 35
        self.pending_move = None

        # 4. Build Scene
        self.setup_board()
        self.create_ui()
        
        # 5. Events & Tasks
        self.taskMgr.add(self.input_ctrl.update_camera, "CamTask")
        self.accept("mouse1", self.input_ctrl.on_mousedown)
        self.accept("mouse1-up", self.input_ctrl.on_mouseup)
        self.accept("wheel_up", lambda: setattr(self, 'distance', max(20, self.distance - 3)))
        self.accept("wheel_down", lambda: setattr(self, 'distance', min(90, self.distance + 3)))
        
        self.win.setCloseRequestEvent('quit_event')
        self.accept('quit_event', self.quit_game)

    def setup_board(self):
        self.board_np = self.loader.loadModel("Board.glb")
        self.board_np.reparentTo(self.render)
        self.board_np.setScale(20)
        self.board_np.setCollideMask(BitMask32.bit(1))
        
        self.board_min, self.board_max = self.board_np.getTightBounds()
        self.square_size = (self.board_max.x - self.board_min.x) / 8

        # --- REFINED STUDIO LIGHTING (For Marble Pieces) ---
        self.render.clearLight()

        al = AmbientLight('al')
        al.setColor((0.4, 0.4, 0.45, 1)) 
        self.render.setLight(self.render.attachNewNode(al))

        dl = DirectionalLight('dl')
        dl.setColor((0.9, 0.9, 0.9, 1)) 
        dnp = self.render.attachNewNode(dl)
        dnp.setHpr(45, -45, 0) 
        self.render.setLight(dnp)

        rim = DirectionalLight('rim')
        rim.setColor((0.7, 0.7, 0.9, 1)) 
        rnp = self.render.attachNewNode(rim)
        rnp.setHpr(-135, -25, 0) 
        self.render.setLight(rnp)

        self.render.setShaderAuto()

    def create_ui(self):
        # Clean Light Ivory Background
        self.setBackgroundColor(0.98, 0.98, 0.92, 1)

        self.status_display = OnscreenText(text="Chess Session", pos=(0, 0.88), 
                                           scale=0.07, fg=(0.1, 0.1, 0.1, 1), 
                                           mayChange=True)
        
        # Main Menu Frame
        self.menu_frame = DirectFrame(frameColor=(0.02, 0.02, 0.05, 0.9), 
                                     frameSize=(-0.8, 0.8, -0.7, 0.6),
                                     pos=(0, 0, 0))
        
        DirectButton(text="PLAY VS AI", scale=0.08, pos=(0, 0, 0.12), 
                     parent=self.menu_frame, command=self.select_difficulty_menu,
                     frameColor=(0.8, 0.8, 0.8, 1), text_fg=(0, 0, 0, 1))
        
        DirectButton(text="2 PLAYERS", scale=0.08, pos=(0, 0, -0.12), 
                     parent=self.menu_frame, command=self.start_game, extraArgs=[False],
                     frameColor=(0.2, 0.2, 0.3, 1), text_fg=(1, 1, 1, 1))

        # --- AI TUTOR REASON PANEL (RESTORED) ---
        self.reason_panel = DirectFrame(frameColor=(0.05, 0.05, 0.1, 0.9),
                                       frameSize=(-0.9, 0.9, -0.2, 0.2),
                                       pos=(0, 0, -0.6))
        
        OnscreenText(text="AI ANALYSIS", parent=self.reason_panel,
                     pos=(0, 0.28), scale=0.06, fg=(1, 0.8, 0.2, 1))
        
        self.reason_text = OnscreenText(text="", parent=self.reason_panel,
                                       pos=(0, 0), scale=0.045, fg=(1, 1, 1, 1),
                                       align=TextNode.ACenter, wordwrap=35)   
        
        DirectButton(text="CLOSE", scale=0.05, pos=(0, 0, -0.32),
                     parent=self.reason_panel, frameColor=(0.6, 0.2, 0.2, 1),
                     text_fg=(1, 1, 1, 1), command=lambda: self.reason_panel.hide(),
                     frameSize=(-4, 4, -1, 1.4))

        self.reason_panel.hide()

    def select_difficulty_menu(self):
        self.menu_frame.hide()
        self.diff_frame = DirectFrame(frameColor=(0.02, 0.02, 0.05, 0.9), 
                                     frameSize=(-0.8, 0.8, -0.8, 0.7),
                                     pos=(0, 0, 0))
        
        OnscreenText(text="SELECT DIFFICULTY", parent=self.diff_frame, 
                     pos=(0, 0.5), scale=0.07, fg=(1, 1, 1, 1))
        
        levels = [("BEGINNER", 0, (0.2, 0.5, 0.2, 1)), ("MEDIUM", 5, (0.2, 0.4, 0.6, 1)),
                  ("CHALLENGE", 10, (0.7, 0.4, 0.1, 1)), ("EXPERT", 20, (0.6, 0.1, 0.1, 1))]
        
        for i, (name, val, color) in enumerate(levels):
            DirectButton(text=name, scale=0.055, pos=(0, 0, 0.25 - (i * 0.18)), 
                         parent=self.diff_frame, frameColor=color,
                         frameSize=(-10.0, 10.0, -1.1, 1.5), 
                         command=self.finalize_ai_start, extraArgs=[val])

        DirectButton(text="CANCEL", scale=0.05, pos=(0, 0, -0.6), 
                     parent=self.diff_frame, command=self.cancel_difficulty,
                     frameColor=(0.3, 0.3, 0.3, 1), frameSize=(-6, 6, -1, 1.4))

    def finalize_ai_start(self, level):
        self.game.set_ai_level(level)
        if hasattr(self, 'diff_frame'): self.diff_frame.destroy()
        self.start_game(True)

    def cancel_difficulty(self):
        if hasattr(self, 'diff_frame'): self.diff_frame.destroy()
        self.menu_frame.show()
    
    def update_camera(self, task):
        # This is the math that makes the 3D board rotate
        if self.input_ctrl.rotating:
            p = self.win.getPointer(0)
            self.heading -= (p.getX() - self.input_ctrl.last_mx) * 0.2
            self.pitch = max(15, min(75, self.pitch + (p.getY() - self.input_ctrl.last_my) * 0.2))
            self.input_ctrl.last_mx, self.input_ctrl.last_my = p.getX(), p.getY()
        
        h, pr = math.radians(self.heading), math.radians(self.pitch)
        d = self.distance
        # Sets the camera position in 3D space
        self.camera.setPos(d * math.cos(pr) * math.sin(h), 
                          -d * math.cos(pr) * math.cos(h), 
                           d * math.sin(pr))
        self.camera.lookAt(0, 0, 0)
        return task.cont

    def start_game(self, use_ai):
        self.game.ai_mode = use_ai
        self.menu_frame.hide()
        
        # Mode Label
        self.mode_label = OnscreenText(text=f"Mode: {'AI' if use_ai else '2-Player'}", 
                                      pos=(-1.2, 0.9), scale=0.05, fg=(0.1, 0.1, 0.1, 1), align=TextNode.ALeft)
        
        # Game Controls
        self.btn_back = DirectButton(text="Main Menu", scale=0.06, pos=(1.1, 0, 0.9), command=self.return_to_menu)
        self.btn_undo = DirectButton(text="Undo", scale=0.06, pos=(-0.5, 0, -0.85), command=self.undo)
        self.btn_redo = DirectButton(text="Redo", scale=0.06, pos=(-0.1, 0, -0.85), command=self.redo)
        
        # Tutor Button (Only for AI mode)
        self.tutor_btn = DirectButton(text="Show Reason", scale=0.06, pos=(0.4, 0, -0.9), 
                                     command=self.show_tutor_reason)
        if not use_ai: self.tutor_btn.hide()

        self.refresh_all()

    def show_tutor_reason(self):
        # Show the panel with a fun loading message
        self.reason_text.setText("AI Coach is scanning the battlefield...")
        self.reason_panel.show()
        
        def ask_gemini_task(task):
            reason = self.game.get_detailed_explanation()
            self.reason_text.setText(reason)
            return task.done
            
        self.taskMgr.doMethodLater(0.1, ask_gemini_task, "gemini-coach-task")

    def refresh_all(self):
        self.view.refresh()
        self.status_display.setText(self.game.get_status_text())

    def undo(self): 
        if self.game.undo(): self.refresh_all()

    def redo(self): 
        if self.game.redo(): self.refresh_all()

    def handle_move_finished(self):
        self.reason_panel.hide()
        self.refresh_all()
        if self.game.ai_mode and self.game.board.turn == chess.BLACK and not self.game.board.is_game_over():
            self.taskMgr.doMethodLater(0.5, self.ai_auto_move, "ai-move-task")

    def show_promotion_menu(self, start_pos, end_pos):
        # This creates the popup so the 10-year-old can choose a Queen
        self.promo_frame = DirectFrame(frameColor=(0, 0, 0, 0.9),
                                     frameSize=(-0.5, 0.5, -0.6, 0.2),
                                     pos=(0, 0, 0))
        
        OnscreenText(text="CHOOSE YOUR POWER", parent=self.promo_frame,
                     pos=(0, 0.05), scale=0.06, fg=(1, 1, 1, 1))

        options = [("QUEEN", chess.QUEEN), ("ROOK", chess.ROOK), 
                   ("BISHOP", chess.BISHOP), ("KNIGHT", chess.KNIGHT)]

        for i, (name, piece_type) in enumerate(options):
            DirectButton(text=name, scale=0.06, pos=(0, 0, -0.1 - (i * 0.12)),
                         parent=self.promo_frame,
                         command=self.handle_promotion,
                         extraArgs=[start_pos, end_pos, piece_type])

    def handle_promotion(self, start, end, piece_type):
        # Actually finishes the move and turns the pawn into the new piece
        result = self.game.move_piece(start, end, promotion=piece_type)
        if result is True:
            self.promo_frame.destroy()
            self.handle_move_finished()
    def ai_auto_move(self, task):
        move = self.game.get_ai_move_with_analysis()
        if move:
            self.game.board.push(move)
            self.refresh_all()
        return task.done

    def return_to_menu(self):
        self.btn_back.hide()
        self.btn_undo.hide()
        self.btn_redo.hide()
        self.mode_label.hide()
        self.tutor_btn.hide()
        self.reason_panel.hide() 
        self.view.clear_all_pieces()
        self.game.board.reset()
        self.menu_frame.show()

    def quit_game(self):
        if hasattr(self.game, 'engine') and self.game.engine: self.game.engine.quit()
        sys.exit()

if __name__ == "__main__":
    app = ChessApp()
    app.run()