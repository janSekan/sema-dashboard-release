"""Pure parser: move only a known 02:00 reboot, preserve every other cron job."""
import shlex

def rewrite(text,system=False):
    lines=[];count=0
    for line in text.splitlines():
        stripped=line.strip()
        if not stripped or stripped.startswith('#'):
            lines.append(line);continue
        parts=stripped.split(None,6 if system else 5)
        if len(parts)<(7 if system else 6):lines.append(line);continue
        schedule=parts[:5];actor=parts[5] if system else 'root';command=parts[6] if system else parts[5]
        if 'reboot' not in command and 'shutdown' not in command:lines.append(line);continue
        words=shlex.split(command)
        if words and words[0]=='sudo':
            words=words[1:]
            if words and words[0]=='-n':words=words[1:]
        allowed=words in [['reboot'],['/sbin/reboot'],['/usr/sbin/reboot'],['systemctl','reboot'],['/usr/bin/systemctl','reboot'],['shutdown','-r','now'],['/sbin/shutdown','-r','now'],['/usr/sbin/shutdown','-r','now']]
        if not allowed or actor!='root' or schedule!=['0','2','*','*','*']:
            raise ValueError('Unrecognized reboot job; preserve and review it')
        count+=1;lines.append('# SEMA RAM pilot moved nightly reboot: '+stripped)
    return '\n'.join(lines)+'\n',count
