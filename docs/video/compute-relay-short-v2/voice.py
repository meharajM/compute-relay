from pathlib import Path
from kokoro_onnx import Kokoro
import soundfile as sf, numpy as np
p=Path.home()/'.cache/hyperframes/tts'
k=Kokoro(str(p/'models/kokoro-v1.0.onnx'),str(p/'voices/voices-v1.0.bin'))
lines=['Your Mac is running hot.','That old Linux laptop? Still on vacation.','Give it a job.','Grab Compute Relay on GitHub. Choose the public release.','Start Worker on Linux. Start Host on your Mac.','Compare the S S H fingerprints before pairing. Only use a trusted account.','Connect Codex, then ask,','Run my tests on Linux.','The laptop does the work.','You get the results, right where you code.','Search GitHub for Compute Relay.']
clips=[]
for i,line in enumerate(lines):
 a,s=k.create(line,voice='af_heart',speed=1.07,lang='en-us')
 a=a[:np.where(abs(a)>.008)[0][-1]+2000]
 start=sum(map(len,clips))/s
 print(i,start,round(len(a)/s,2),line,flush=True)
 clips+=[a,np.zeros(int(s*(.27 if i!=10 else 1.15)))]
sf.write('voice.wav',np.concatenate(clips),s)
print(sum(map(len,clips))/s)
