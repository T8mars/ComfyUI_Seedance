from pathlib import Path
import io
import json
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from ComfyUI_Seedance import NODE_CLASS_MAPPINGS, nodes
from ComfyUI_Seedance.core import dec09_models as spec, h3_token, seedream55
from ComfyUI_Seedance.core.client import SeedanceAPIError

FAST = "Minimax_H3_ComfyUI_CharSwap_Fast_Token"
LAYERS = "Zhenzhen_Image_NB_3_Layer_Decomposition"
REF = torch.zeros((1, 8, 8, 3))


class ModelContracts(unittest.TestCase):
    def test_new_and_old_registrations(self):
        fast = NODE_CLASS_MAPPINGS[FAST]
        self.assertEqual(list(fast.INPUT_TYPES()["required"]), ["image1","video1","seconds"])
        self.assertEqual(fast.INPUT_TYPES()["required"]["seconds"][0], [str(i) for i in range(5,16)])
        self.assertTrue(fast.SEEDANCE_CACHE_ONLY_SEED)
        wrapper = NODE_CLASS_MAPPINGS["SeedanceConcurrent_"+FAST+"_Submit"]
        self.assertFalse(hasattr(wrapper,"VALIDATE_INPUTS"))
        self.assertEqual(wrapper.INPUT_TYPES(),fast.INPUT_TYPES())
        self.assertNotIn("SeedanceConcurrent_"+LAYERS+"_Submit",NODE_CLASS_MAPPINGS)
        self.assertTrue(NODE_CLASS_MAPPINGS[LAYERS].OUTPUT_IS_LIST[0:2] == (True, True))
        self.assertFalse(NODE_CLASS_MAPPINGS[LAYERS].SEEDANCE_CACHE_ONLY_SEED)
        self.assertEqual(h3_token.PROFILES["charswap"][0], "minimax-h3-comfyui-charswap-token")
        self.assertIs(NODE_CLASS_MAPPINGS["Zhenzhen_Image_NB_3"], nodes.ZhenzhenImageNB3)

    def test_video_request_omits_unused_fields_and_checks_media_duration(self):
        source = b"sizeftyp"+b"data"
        with patch.object(spec,"video_to_bytes",return_value=(source,"mp4")), \
             patch.object(spec,"probe_video",return_value={"duration":5.05}) as probe:
            body, media = spec.fast_prepare(dict(image1=REF,video1="fixture.mp4",seconds="5",seed=4,
                                                 resolution="768p",ratio="auto"))
            self.assertEqual(body,{"model":spec.FAST,"seconds":"5","metadata":{}})
            self.assertEqual([item[0] for item in media],["images","video_url"])
            self.assertEqual(media[1][1:3],("source.mp4","video/mp4"))
            self.assertEqual(probe.call_args.args,(source,"mp4"))
            with self.assertRaisesRegex(SeedanceAPIError,"cannot exceed"):
                spec.fast_prepare(dict(image1=REF,video1="fixture.mp4",seconds="6"))
        with patch.object(spec,"video_to_bytes",return_value=(source,"mov")):
            with self.assertRaisesRegex(SeedanceAPIError,"MP4"):
                spec.fast_prepare(dict(image1=REF,video1="fixture.mov",seconds="5"))
        for args in (dict(seconds=5),dict(seconds="4"),dict(seconds="16"),
                     dict(seconds="5",image1=REF,image2=REF,video1="clip.mp4"),dict(seconds="5",image1=REF)):
            with self.subTest(args=args), self.assertRaises(SeedanceAPIError):
                spec.fast_request(args, True)

    def test_layer_options_and_native_seed(self):
        self.assertEqual(spec.layers_request({}), {"model":spec.LAYERS,"metadata":{
            "aspect_ratio":"auto","resolution":"2K","num_layers":4}})
        self.assertEqual(spec.layers_request(dict(prompt="Use clean edges.",resolution="4k",aspect_ratio="4:5",
                            layer_descriptions="  background\n\nperson\n text  ",num_layers=4,seed=0)),
                         {"model":spec.LAYERS,"prompt":"Use clean edges.","seed":0,"metadata":{
                             "resolution":"4K","aspect_ratio":"4:5","layers":["background","person","text"]}})
        full = "\r\n".join(chr(97 + i) * 500 for i in range(6))
        self.assertEqual(len(spec.layers_request({"layer_descriptions": full})["metadata"]["layers"]), 6)
        for args in (dict(num_layers=2),dict(num_layers=7),dict(num_layers=True),dict(seed=-2),
                     dict(resolution="0.5K"),dict(aspect_ratio="custom"),dict(prompt="a"*10001),
                     dict(layer_descriptions="background\nforeground"),
                     dict(layer_descriptions="background\n"+"a"*501+"\ntext")):
            with self.subTest(args=args), self.assertRaises(SeedanceAPIError):
                spec.layers_request(args)

    def test_full_list_is_mandatory_and_metadata_uses_zindex(self):
        urls=[f"https://example.test/{i}.png" for i in range(3)]
        layers=[dict(zindex=i,url=url,label=str(i)) for i,url in enumerate(urls)]
        content={"image_urls":urls,"layers":layers[::-1]}
        for response in ({"data":{"content":content}},{"data":{"data":{"content":content}}}):
            self.assertEqual(spec.layer_results(response),(urls,layers))
        self.assertEqual(spec.layer_results({"data":{"content":{"image_urls":urls}}}),(urls,[]))
        for invalid in ({"image_url":urls[0]}, {"image_urls":urls[:2]},
                        {"image_urls":urls,"layers":[dict(zindex=0,url=urls[0])]*3}):
            with self.subTest(invalid=invalid), self.assertRaises(SeedanceAPIError):
                spec.layer_results({"data":{"content":invalid}})

    def test_layer_node_preserves_original_png_and_masks(self):
        urls=[f"https://example.test/{i}.png" for i in range(3)]
        encoded=[]
        for i in range(3):
            im=Image.new("RGBA",(8,8),(255,50,0,255 if i==0 else 30*i))
            buf=io.BytesIO()
            im.save(buf,format="PNG")
            encoded.append(buf.getvalue())
        response={"data":{"content":{"image_urls":urls}}}
        def download(url,decode,*args):
            return decode(encoded[urls.index(url)])
        cls=NODE_CLASS_MAPPINGS[LAYERS]
        with TemporaryDirectory() as folder, patch.dict("os.environ",{"SEEDANCE_OUTPUT_DIR":folder}), \
             patch.object(nodes,"get_config",return_value={}), \
             patch.object(nodes,"upload_media",return_value="https://example.test/source.png"), \
             patch.object(nodes,"submit_image_task",return_value="fixture") as submit, \
             patch.object(nodes,"poll_image_task",return_value=response), \
             patch.object(seedream55,"_download_and_decode_image",side_effect=download):
            r=cls().execute(image=REF,seed=102)["result"]
            self.assertEqual(submit.call_args.args[0]["seed"],102)
            self.assertEqual(r[3],3)
            for file,raw in zip(json.loads(r[6]),encoded):
                self.assertEqual(Path(file).read_bytes(),raw)
        self.assertEqual(len(r[0]),len(r[1]))
        self.assertAlmostEqual(float(r[1][0].mean()),0.0)
        self.assertAlmostEqual(float(r[1][1].mean()),225/255,places=5)

    def test_workflow_graphs_and_blank_keys(self):
        for key, model, links, saver in ((FAST,spec.FAST,4,"SaveVideo"),(LAYERS,spec.LAYERS,5,"SaveImage")):
            obj=json.loads((ROOT/"examples"/(model+".json")).read_text(encoding="utf-8"))
            by_id={node["id"]:node for node in obj["nodes"]}
            cfg=[n for n in by_id.values() if n["type"]=="Seedance_Config"]
            self.assertEqual(cfg[0]["widgets_values"],["https://api.seedance.nz",""])
            self.assertIn(key,{n["type"] for n in by_id.values()})
            self.assertIn(saver,{n["type"] for n in by_id.values()})
            self.assertEqual(len(obj["links"]),links)
            for edge,o,out,t,inp,type_ in obj["links"]:
                self.assertIn(edge,by_id[o]["outputs"][out]["links"])
                self.assertEqual((by_id[t]["inputs"][inp]["type"],by_id[t]["inputs"][inp]["link"]),(type_,edge))
