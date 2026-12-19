import gzip, sys
from pathlib import Path
import cv2 as cv, numpy as np

root = Path(__file__).resolve().parents[1]


def height():
    a = np.hstack(
        [
            np.frombuffer(
                gzip.open(Path(sys.argv[1]) / f"N52E0{i}.hgt.gz").read(), ">i2"
            ).reshape(3601, 3601)[:, :3600]
            for i in [20, 21]
        ]
    )
    return a[1278:2250, 3058:4646].astype("f")


if __name__ == "__main__":
    cv.imwrite(
        "../dem.png",
        cv.resize(np.clip((height() - 74) * 6, 0, 255).astype("uint8"), (680, 680)),
    )
