from math import pi, sin, cos

from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from direct.actor.Actor import Actor
import simplepbr
from direct.interval.IntervalGlobal import Sequence
from panda3d.core import Point3


class MyApp(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)

        simplepbr.init()

        self.setBackgroundColor(0.2, 0.2, 0.2, 1)

       
        # Load and transform the panda actor.
        self.boxman=Actor("../models/ash1.glb")
        self.boxman.setScale(1)
        self.boxman.setPos(0, 10, 0)
        self.boxman.reparentTo(self.render)
        self.boxman.listJoints()

        self.Lhand=self.boxman.controlJoint(None, "modelRoot", "boneLeft")
        self.Lhand.setHpr(-180, 0, -90)
    

app = MyApp()
app.run()
