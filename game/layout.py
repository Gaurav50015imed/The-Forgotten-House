"""Basement geometry in tiles (no pygame, so paths can be tested)."""
TOP, COLS, ROWS = 48, 40, 23
WALLS = [(0,0,40,1), (0,22,40,1), (0,0,1,23), (39,0,1,23), (1,8,5,1), (9,8,22,1), (34,8,5,1),
         (1,14,8,1), (12,14,16,1), (31,14,8,1), (13,1,1,7), (26,1,1,7), (16,11,2,1),
         (24,11,2,1), (20,17,1,5)]
THINGS = [  # id, name, rect, solid
    ("up","Stairs Up",(2,19,2,2),True), ("maint","Maintenance Note",(2,4,1,1),False),
    ("generator","Generator",(5,4,4,2),True), ("sw_breaker","Breaker Switch",(3,1,1,1),True),
    ("sw_starter","Starter Switch",(7,1,1,1),True), ("sw_fuel","Fuel Switch",(11,1,1,1),True),
    ("belt","Drive Belt",(36,2,1,1),False), ("research","Stained Notes",(29,3,2,1),True),
    ("seal","Sealed Iron Door",(18,8,4,1),True), ("crank","Crank Handle",(35,19,1,1),False),
    ("wardrobe","Wardrobe",(2,9,2,2),True), ("wardrobe","Wardrobe",(36,9,2,2),True),
    ("wardrobe","Wardrobe",(22,19,2,2),True), ("evnote","Torn Note",(20,12,1,1),False),
    ("attic","Attic Staircase",(36,17,2,3),True)]
PATROL = [(7,11), (32,11), (32,18), (10,18), (32,4)]
ARRIVAL = (5,18)

def blocked():
    rects = WALLS + [t[2] for t in THINGS if t[3]]
    return {(x+i, y+j) for x,y,w,h in rects for i in range(w) for j in range(h)}

ATTIC_TOP, ATTIC_ARRIVAL = 24, (5,18)
ATTIC_WALLS = [(0,0,40,1), (0,22,40,1), (0,0,1,23), (39,0,1,23), (1,14,5,1), (9,14,10,1),
               (22,14,10,1), (35,14,4,1), (13,1,1,13), (26,1,1,13)]
ATTIC_THINGS = [
    ("down","Stairs Down",(2,19,2,2),True), ("horse","Rocking Horse",(3,4,2,2),True),
    ("drawing","Child's Drawing",(9,3,1,1),False), ("order","Evelyn's Diary",(3,10,2,2),True),
    ("cradle","Cradle",(16,9,3,2),True), ("first","Damaged Photograph",(20,6,1,1),False),
    ("chest","Wooden Chest",(23,9,2,2),True), ("mistake","Arthur's Research",(30,4,4,2),True),
    ("ownnotes","Pile of Notes",(35,9,2,2),True), ("passage","Hidden Passage",(14,5,1,3),True),
    ("pt0","Portrait",(15,2,2,2),True), ("pt1","Portrait",(18,2,2,2),True),
    ("pt2","Portrait",(21,2,2,2),True), ("pt3","Portrait",(24,2,2,2),True)]

CHAMBER_ARRIVAL = (20,18)
CHAMBER_THINGS = [
    ("doorway","Doorway to the Hollow",(18,1,4,3),True), ("seal_truth","Seal of Truth",(19,7,2,2),True),
    ("seal_sacrifice","Seal of Sacrifice",(10,10,2,2),True), ("seal_memory","Seal of Memory",(28,10,2,2),True),
    ("altar","Altar",(18,12,4,2),True), ("manuscript","Arthur's Manuscript",(13,15,2,2),True),
    ("mirror","Broken Mirror",(31,3,3,4),True), ("exit","Stairway Out",(2,19,2,2),True),
    ("back","Passage to the Attic",(36,19,2,2),True)]
