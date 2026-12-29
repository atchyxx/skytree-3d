# 連番画像 → MP4   blender -b --factory-startup -P encode.py
import bpy,os
H=os.path.dirname(os.path.abspath(__file__));s=bpy.context.scene
fs=sorted(x for x in os.listdir(H+"/frames") if x.endswith(".jpg"));assert len(fs)==960,len(fs)
s.sequence_editor_create();e=s.sequence_editor;c=e.strips
st=c.new_image("f",H+"/frames/"+fs[0],1,1)
for f in fs[1:]:st.elements.append(f)
st.frame_final_duration=len(fs)
s.frame_start=1;s.frame_end=len(fs);r=s.render;r.fps=24;r.resolution_x=1920;r.resolution_y=1080;r.resolution_percentage=100
s.view_settings.view_transform='Standard'
r.image_settings.media_type='VIDEO';r.image_settings.file_format='FFMPEG'
r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.constant_rate_factor='HIGH';r.ffmpeg.gopsize=24
r.filepath=H+"/東京スカイツリーができるまで.mp4";r.use_file_extension=False
bpy.ops.render.render(animation=True)
