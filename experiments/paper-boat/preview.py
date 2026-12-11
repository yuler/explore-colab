# Cell 3: inline playback of /content/boat.mp4 in a Colab cell.
import base64
from IPython.display import HTML, display

with open("/content/boat.mp4", "rb") as f:
    data = base64.b64encode(f.read()).decode()
display(HTML(
    f'<video width="640" height="360" controls loop autoplay muted>'
    f'<source src="data:video/mp4;base64,{data}" type="video/mp4"></video>'
))
