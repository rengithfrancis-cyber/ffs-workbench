#!/usr/bin/env python3
"""0.99.30 (Codex review R-42): the images the Deploy workflow may delete from the shared ECR repository.

ECR's own lifecycle rules can only expire images (a rule that "keeps" protected images still expires them past its count), so the
repository has no lifecycle policy and the pipeline trims it itself. Only images whose every tag is a build tag (sha-<12 hex>) are
candidates: an image tagged keep-<12 hex>, the tag every image a stage may start must carry (the pipeline adds it before a stage job
can run the image, and the stage module accepts no other tag), is never deleted, however many there are. Untagged images and images
with any other tag are left alone. Of the candidates, the newest `keep` are kept, and so is the image the current run built.

Input: `aws ecr describe-images --output json`. Output: one JSON array of at most 100 imageIds per line (the BatchDeleteImage limit).
"""
import argparse
import json
import re
import sys
from datetime import datetime

BUILD = re.compile(r'^sha-[0-9a-f]{12}$')
PROTECTED = re.compile(r'^keep-[0-9a-f]{12}$')


def pushed(image):
    """imagePushedAt as seconds: the AWS CLI prints ISO 8601 (CLI v2) or epoch seconds (with cli_timestamp_format = none)."""
    v = image['imagePushedAt']
    return float(v) if isinstance(v, (int, float)) else datetime.fromisoformat(str(v).replace('Z', '+00:00')).timestamp()


def removable(images, keep, current_tag=None):
    """The digests to delete: unprotected build images beyond the newest `keep`, never the current run's image."""
    if keep < 1:
        raise ValueError('At least one unprotected image is kept.')
    candidates = [i for i in images
                  if i.get('imageTags') and all(BUILD.match(t) for t in i['imageTags'])
                  and not any(PROTECTED.match(t) for t in i['imageTags']) and current_tag not in i['imageTags']]
    candidates.sort(key=lambda i: (pushed(i), i['imageDigest']), reverse=True)   # newest first
    return [i['imageDigest'] for i in candidates[keep:]]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('images', help='describe-images JSON file')
    p.add_argument('--keep', type=int, required=True)
    p.add_argument('--current-tag', default=None)
    a = p.parse_args(argv)
    with open(a.images) as f:
        images = json.load(f)['imageDetails']
    digests = removable(images, a.keep, a.current_tag)
    for n in range(0, len(digests), 100):
        print(json.dumps([{'imageDigest': d} for d in digests[n:n + 100]]))
    print(f'{len(digests)} unprotected image(s) to delete; {sum(1 for i in images if any(PROTECTED.match(t) for t in i.get("imageTags") or []))} '
          'protected image(s) kept.', file=sys.stderr)


if __name__ == '__main__':
    main()
