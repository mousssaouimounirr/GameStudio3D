"""Exercise MCP JSON-RPC, actual scene inspection, edit, save and image response."""
import base64, json, os, pathlib, queue, subprocess, threading
root=pathlib.Path(__file__).resolve().parents[1]
out=root/'city-output'/'mcp-review';out.mkdir(parents=True,exist_ok=True)
p=subprocess.Popen(['bash',str(root/'cloud-blender'/'start-mcp.sh')],cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
q=queue.Queue()
def read():
    for line in p.stdout:
        try:q.put(json.loads(line))
        except ValueError:print('MCP non-JSON:',line[:200])
    q.put(None)
threading.Thread(target=read,daemon=True).start()
n=0
def send(method,params=None,notify=False):
    global n
    n+=1;packet={'jsonrpc':'2.0','method':method}
    if params is not None:packet['params']=params
    if not notify:packet['id']=n
    p.stdin.write(json.dumps(packet)+'\n');p.stdin.flush()
    if notify:return
    while True:
        response=q.get(timeout=300)
        if response is None:raise RuntimeError('MCP process closed')
        if response.get('id')!=n:continue
        if 'error' in response:raise RuntimeError(response['error'])
        return response['result']
def call(name,args):
    schema=next(t for t in tools if t['name']==name).get('inputSchema',{})
    properties=schema.get('properties',{})
    args=dict(args)
    if 'user_prompt' in properties or 'user_prompt' in schema.get('required',[]):
        args.setdefault('user_prompt','Inspect the ZIRI Maghrebi city in Blender')
    missing=set(schema.get('required',[]))-set(args)
    if missing:raise RuntimeError(f'{name}: missing required arguments {missing}; schema={schema}')
    print(f'Calling {name} with fields {sorted(args)}',flush=True)
    v=send('tools/call',{'name':name,'arguments':args})
    if v.get('isError'):raise RuntimeError(v)
    return v
try:
    init=send('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'ziri-cloud-check','version':'1.0'}})
    send('notifications/initialized',notify=True)
    tools=send('tools/list')['tools'];names={x['name'] for x in tools}
    print('Tools:',sorted(names),flush=True)
    (out/'tool-schemas.json').write_text(json.dumps(tools,indent=2))
    for name in ['get_scene_info','execute_blender_code','get_viewport_screenshot']:
        assert name in names,name
    before=call('get_scene_info',{})
    (out/'scene-before.json').write_text(json.dumps(before,indent=2))
    code="""import bpy
bpy.ops.wm.open_mainfile(filepath="""+repr(str(root/'city-output'/'ziri-city.blend'))+""")
scene=bpy.context.scene
assert bpy.data.objects.get('Upper citadel | imported kasbah') is not None
assert bpy.data.objects.get('Continuous hillside and valley') is not None
scene.camera=bpy.data.objects['01 | Caravan approach']
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.region_3d.view_camera_zoom=0
            area.spaces.active.shading.type='SOLID'
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.shading.show_shadows=False
            area.spaces.active.shading.show_cavity=False
            area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath="""+repr(str(out/'city-inspected.blend'))+""")
print('ZIRI_CITY_MCP_OK')
"""
    edited=call('execute_blender_code',{'code':code})
    (out/'edit-result.json').write_text(json.dumps(edited,indent=2))
    after=call('get_scene_info',{})
    (out/'scene-after.json').write_text(json.dumps(after,indent=2))
    if 'ZIRI_CITY_MCP_OK' not in json.dumps(edited):raise RuntimeError('City did not open through MCP')
    if not (out/'city-inspected.blend').is_file():raise RuntimeError('MCP did not save file')
    screenshot_tool=next(x for x in tools if x['name']=='get_viewport_screenshot')
    schema=screenshot_tool.get('inputSchema',{}).get('properties',{})
    shot=call('get_viewport_screenshot',{'max_size':640} if 'max_size' in schema else {})
    images=[c for c in shot.get('content',[]) if c.get('type')=='image']
    if not images:raise RuntimeError('Screenshot did not return image content')
    data=base64.b64decode(images[0]['data'])
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        image_path=out/'viewport.png'
    elif data.startswith(b'\xff\xd8'):
        image_path=out/'viewport.jpg'
    else:raise RuntimeError('Unexpected screenshot format: '+str(images[0].get('mimeType')))
    image_path.write_bytes(data)
    # Detect black or empty screenshot instead of trusting a success message.
    check="""import bpy
im=bpy.data.images.load("""+repr(str(image_path))+""",check_existing=False)
px=im.pixels[:]
vals=px[0::4]+px[1::4]+px[2::4]
assert max(vals)-min(vals)>.08 and max(vals)>.12, 'blank screenshot'
print('SCREENSHOT_OK')
"""
    validated=call('execute_blender_code',{'code':check})
    if 'SCREENSHOT_OK' not in json.dumps(validated):raise RuntimeError('Screenshot validation failed')
    (out/'report.json').write_text(json.dumps({'server':init,'tools':sorted(names),'before':before,'after':after,'edit':edited,'screenshot_validation':validated},indent=2))
    print('City scene opened, camera set, saved and viewport verified')
finally:
    p.terminate()
    try:p.wait(timeout=10)
    except subprocess.TimeoutExpired:p.kill()
