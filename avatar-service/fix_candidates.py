import re
import pathlib

p = pathlib.Path('/opt/ai-consultant/avatar-service/services/webrtc_streamer.py')
c = p.read_text()

# Find the old candidate_lines section in result_lines
old_block = "            + candidate_lines\n        )"
new_block = """        # Reformat candidates: aiortc uses hex foundations (e.g. "3e6ca587...") and
        # no "generation" attribute. Chrome expects numeric foundations and "generation 0".
        reformatted_candidates = []
        for idx, cline in enumerate(candidate_lines):
            m = re.match(
                r'a=candidate:(\\S+)\\s+(\\d+)\\s+(\\S+)\\s+(\\d+)\\s+(\\S+)\\s+(\\d+)\\s+typ\\s+(\\S+)(.*)',
                cline
            )
            if m:
                _, component, proto, priority, ip, port, typ, rest = m.groups()
                rest = rest.strip()
                rest = re.sub(r'\\s*(generation|network-id)\\s+\\S+', '', rest).strip()
                new_foundation = str(idx)
                candidate = (
                    f"a=candidate:{new_foundation} {component} {proto} {priority} "
                    f"{ip} {port} typ {typ}"
                )
                if rest:
                    candidate += f" {rest}"
                candidate += " generation 0"
                reformatted_candidates.append(candidate)
            else:
                reformatted_candidates.append(cline)

        # Rebuild in Chrome's expected order
        result_lines = (
            session_lines
            + media_header
            + media_before_ice
            + ice_lines
            + ([setup_line] if setup_line else [])
            + ssrc_lines
            + codec_lines
            + reformatted_candidates
        )"""

# Also need to add the import for re and the candidate_lines comment fix
old_comment = '    candidate_lines = []    # a=candidate, a=end-of-candidates'
new_comment = '    candidate_lines = []    # a=candidate'

if old_block in c:
    c = c.replace(old_block, new_block)
    print("RESULT_LINES FIXED")
else:
    print("RESULT_LINES NOT FOUND")

if old_comment in c:
    c = c.replace(old_comment, new_comment)
    print("COMMENT FIXED")
else:
    print("COMMENT NOT FOUND")

p.write_text(c)
print("DONE")
