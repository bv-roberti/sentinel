"""Render actual fit-study STL geometry with labeled component envelopes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.home()/'.cache/sentinel-mechanical-python'))
import vtk

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'mechanical'
renderer=vtk.vtkRenderer()
renderer.SetBackground(.95,.96,.98)
def actor(source,color,opacity=1,offset=(0,0,0)):
    mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(source.GetOutputPort())
    a=vtk.vtkActor();a.SetMapper(mapper);a.GetProperty().SetColor(*color)
    a.GetProperty().SetOpacity(opacity);a.SetPosition(*offset)
    renderer.AddActor(a)
for name,color,opacity,offset in [('base',(.65,.75,.85),.3,(0,0,0)),
                                 ('lid',(.65,.75,.85),.25,(0,0,14)),
                                 ('battery-cradle',(.9,.9,.9),1,(0,0,0))]:
    reader=vtk.vtkSTLReader();reader.SetFileName(str(OUT/f'{name}-FIT-STUDY.stl'));reader.Update()
    assert reader.GetOutput().GetNumberOfCells()>0
    actor(reader,color,opacity,offset)
for bounds,color in [((9,39,3,43,5,6),(.1,.5,.25)),
                     ((8,40,4,44,10.2,16.2),(.55,.6,.65)),
                     ((5,43,4,41,26.5,26.65),(.1,.4,.65)),
                     ((2.7,45.3,51,63.1,26.5,26.65),(.9,.6,.2))]:
    cube=vtk.vtkCubeSource();cube.SetBounds(*bounds);actor(cube,color)
title=vtk.vtkTextActor();title.SetInput('SENTINEL — enclosure fit study\nExploded lid; simplified internal envelopes')
title.GetTextProperty().SetFontSize(22);title.GetTextProperty().SetColor(.1,.18,.25)
title.SetPosition(25,825);renderer.AddActor2D(title)
foot=vtk.vtkTextActor();foot.SetInput('48 x 70 x 28.5 mm | NOT RELEASED\nBlue: GNSS  Orange: LTE  Grey: battery  Green: PCB')
foot.GetTextProperty().SetFontSize(18);foot.GetTextProperty().SetColor(.4,.2,.1)
foot.SetPosition(25,20);renderer.AddActor2D(foot)
window=vtk.vtkRenderWindow();window.AddRenderer(renderer);window.SetSize(1000,900)
window.SetOffScreenRendering(1)
camera=renderer.GetActiveCamera();camera.SetPosition(110,-110,105);camera.SetFocalPoint(24,35,20)
camera.SetViewUp(0,0,1);camera.ParallelProjectionOn();camera.SetParallelScale(52)
window.Render()
shot=vtk.vtkWindowToImageFilter();shot.SetInput(window);shot.Update()
writer=vtk.vtkPNGWriter();writer.SetFileName(str(OUT/'integrated-3d-study.png'))
writer.SetInputConnection(shot.GetOutputPort());writer.Write();window.Finalize()
print(OUT/'integrated-3d-study.png')
