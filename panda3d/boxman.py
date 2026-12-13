from math import pi, sin, cos

from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from direct.actor.Actor import Actor
import simplepbr


class MyApp(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)

        simplepbr.init()

        # Load the environment model.
        self.scene = self.loader.loadModel("models/environment")
        # Reparent the model to render.
        self.scene.reparentTo(self.render)
        # Apply scale and position transforms on the model.
        self.scene.setScale(0.25, 0.25, 0.25)
        self.scene.setPos(-8, 42, 0)

       
        # Load and transform the panda actor.
        self.boxman=Actor("../models/ash1.glb")
        self.boxman.setScale(1)
        self.boxman.setPos(0, 15, 1)
        self.boxman.reparentTo(self.render)

    

app = MyApp()
app.run()
