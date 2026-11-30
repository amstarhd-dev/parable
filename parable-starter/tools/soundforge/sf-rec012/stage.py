"""Stage original fixed-control kernels and derive independent 32x/8x/4x/2x oracles."""

import argparse
import hashlib
from pathlib import Path
import re
import shutil

BASE = "767a3c402b972fc20df8aea0729adf794f4b7a38"
INITIAL = "3442147a3e4aae7c1b1a976c0efd9ec0a4fcdac0"
AA = "2d4a94154f5051e479f70bdafc017a427d93a830"
HASHES = (
    "3fdfaeb754d21cd174a1c5fd67ca23481eaae023b9daa15fed1151dc6beb912f",
    "dd610004fc3506671e53ffe351777285fe7aebd10b80d6bf28d75ec49d312e38",
    "c801cc1429d617db0a8542fc87a213d940f73e7ac079c5e3f829f2d6d17b1282",
    "39404abf870e2d03fd86d4a8f7cebf17a7ce207306826a88635360fabafc950e",
    "8564cd3fe6d1b7671c32ff33709200cb8f4a8d2c637f7fe7fb4e52f8f5f0166e",
)


def stage(source, initial, aa, out):
    inputs=(source / "src/parable_ts808.cpp", source / "include/parable_ts808.h",
            source / "src/ts808_device.h", initial, aa)
    for item,expected in zip(inputs,HASHES):
        actual=hashlib.sha256(item.read_bytes()).hexdigest()
        if actual!=expected:
            raise ValueError(f"Frozen source mismatch: {item}")
        print(actual,item.name)
    out.mkdir()
    for file, tag in ((initial, "initial"), (aa, "aa")):
        shutil.copyfile(file, out / (tag + ".h"))
    original_header = (source / "include/parable_ts808.h").read_text()
    original_device = (source / "src/ts808_device.h").read_text()
    original_source = (source / "src/parable_ts808.cpp").read_text()
    guarded_header = original_header.replace("private:\n", "private:\n    template<unsigned> friend class TsPort;\n", 1)
    guarded_header = guarded_header.replace("bool matrices(bool dc) noexcept;",
        "bool matrices(bool dc, std::array<std::array<double,3>,kNodes>* tridiagonal=nullptr) noexcept;")
    (out / "parable_ts808.h").write_text(guarded_header)
    anchor = original_source.replace("Ts808::matrices(bool dc) noexcept",
        "Ts808::matrices(bool dc, std::array<std::array<double,3>,kNodes>* tridiagonal) noexcept")
    insert = """    if(tridiagonal) for(unsigned i=0;i<kNodes;++i) {
        for(unsigned j=0;j<kNodes;++j)
            if((j+1<i || i+1<j) && a[i][j]!=0)return false;
        (*tridiagonal)[i]={i ? a[i][i-1] : 0, a[i][i], i+1<kNodes ? a[i][i+1] : 0};
    }
"""
    marker = "    for(std::size_t i=0;i<kNodes;++i)inverse[i][i]=1;"
    assert anchor.count(marker)==1
    (out / "port_anchor.cpp").write_text(anchor.replace(marker, insert+marker))
    device_headers = []
    for factor in [2, 4, 8, 32]:
        def derive(text):
            text = re.sub(r"\bTs808\b", "Ts808x" + str(factor), text)
            text = text.replace("ts808_detail", f"ts808x{factor}_detail")
            text = text.replace("parable_ts808.h", f"ts808x{factor}.h").replace(
                "ts808_device.h", f"ts808x{factor}_device.h")
            return text

        header = original_header.replace("kFactor=16, kTaps=769", f"kFactor={factor}, kTaps={48*factor+1}")
        assert header != original_header
        header = header.replace("sizeof(Ts808)<=8192", "sizeof(Ts808)<=16384")
        alias_header = derive(header)
        alias_header = re.sub(r"(struct Ts808Controls .*?; };\n)", "", alias_header)
        alias_header = re.sub(r"enum class Ts808Rate .*?;\n", "", alias_header)
        assert "struct Ts808Controls" not in alias_header and "enum class Ts808Rate" not in alias_header
        alias_header = alias_header.replace("#pragma once", '#pragma once\n#include "parable_ts808.h"')
        (out / f"ts808x{factor}.h").write_text(alias_header)
        (out / f"ts808x{factor}_device.h").write_text(derive(original_device))
        (out / f"ts808x{factor}.cpp").write_text(derive(original_source))
        device_headers.append(f'#include "ts808x{factor}.h"')
    (out / "grid_rates.h").write_text("\n".join(device_headers) + "\n")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "initial", "aa", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    stage(args.source, args.initial, args.aa, args.out)
