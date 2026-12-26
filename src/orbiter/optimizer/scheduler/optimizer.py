from z3 import Int, Optimize, Or, If, sat
opt = Optimize()


class makeset:
#if a task is a project it splits it into different types
#'Energy_Level','Fatigue_Level','Mood_Label','Motivation' find about how these relate to procrastination and completion 