import os
import random
from enum import Enum


class ProType(Enum):
     QUANJU = 1
     JUBU = 2
class OCUILableGenerator:
    jubutypesTxt = ["1.txt","2.txt","3.txt","4.txt"]
    quanjutypesTxt = []
    type = ProType.QUANJU
    path = ""
    content = ""
    root = "/Users/wjf/Documents/ios脚本混淆/混淆模版/UILabel/"
    def __init__(self, name,type:ProType):
        self.name = name
        self.type = type
        self.getChoice()
        self.loadTextByType()
    def loadTextByType(self):
        with open(self.path, "r", encoding="utf-8") as file:
         self.content = file.read()
    def getChoice(self):
       if self.type == ProType.QUANJU:
            self.path = self.root + random.choice(self.quanjutypesTxt)
       else:
            self.path  = self.root + random.choice(self.jubutypesTxt)
if __name__ == "__main__":
    lable = OCUILableGenerator("test",ProType.JUBU)
    print(lable.path)
    print(lable.name)
    print(lable.content)