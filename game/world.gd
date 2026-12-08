extends Node3D

var player: CharacterBody3D
var avatar: Node3D
var orbit: Node3D
var pitch: Node3D
var camera: Camera3D
var spring: SpringArm3D
var yaw := 0.0
var tilt := -0.15
var gait := 0.0
var limbs: Dictionary = {}
var objective: Label
var prompt: Label
var mission := 0
var guard: Node3D
var preview := false
var frames := 0

func _ready():
	preview = "--preview" in OS.get_cmdline_user_args()
	var env := WorldEnvironment.new()
	var settings := Environment.new()
	var sky := Sky.new()
	var atmosphere := ProceduralSkyMaterial.new()
	atmosphere.sky_top_color = Color(0.20,0.40,0.63)
	atmosphere.sky_horizon_color = Color(0.76,0.72,0.61)
	atmosphere.ground_bottom_color = Color(0.29,0.22,0.15)
	atmosphere.ground_horizon_color = Color(0.72,0.61,0.46)
	sky.sky_material = atmosphere
	settings.sky = sky
	settings.background_mode = Environment.BG_SKY
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	settings.ambient_light_sky_contribution = 0.85
	settings.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	settings.fog_enabled = true
	settings.fog_light_color = Color(0.78,0.68,0.54)
	settings.fog_density = 0.003
	if RenderingServer.get_current_rendering_method() == "forward_plus":
		settings.ssao_enabled = true
		settings.ssao_radius = 1.8
		settings.glow_enabled = true
	env.environment = settings
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35,-48,0)
	sun.light_color = Color(1.0,0.87,0.69)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 100
	add_child(sun)
	var landscape: Node3D = load("res://assets/generated/world.glb").instantiate()
	add_child(landscape)
	for child in landscape.find_children("*", "MeshInstance3D", true, false):
		if String(child.name).begins_with("COL_"):
			child.create_trimesh_collision()
	player = CharacterBody3D.new()
	add_child(player)
	player.position = Vector3(0,2.1,30)
	player.floor_snap_length = 0.5
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.height = 1.85
	capsule.radius = 0.32
	collider.shape = capsule
	player.add_child(collider)
	avatar = load("res://assets/generated/avatar.glb").instantiate()
	player.add_child(avatar)
	avatar.position.y = -0.925
	avatar.rotation.y = PI
	for side in ["L","R"]:
		var sign_x := -1.0 if side == "L" else 1.0
		add_limb("leg"+side,Vector3(sign_x*0.13,0.82,0),["Leg_"+side,"Boot_"+side,"Foot_"+side])
		add_limb("arm"+side,Vector3(sign_x*0.25,1.4,0),["Sleeve_"+side,"Bracer_"+side,"Hand_"+side])
	orbit = Node3D.new()
	player.add_child(orbit)
	orbit.position = Vector3(0,0.66,0)
	pitch = Node3D.new()
	orbit.add_child(pitch)
	pitch.rotation.x = tilt
	spring = SpringArm3D.new()
	spring.spring_length = 5.2
	spring.margin = 0.25
	spring.add_excluded_object(player.get_rid())
	pitch.add_child(spring)
	camera = Camera3D.new()
	camera.fov = 66
	camera.far = 400
	spring.add_child(camera)
	camera.current = true
	guard = load("res://assets/generated/avatar.glb").instantiate()
	add_child(guard)
	guard.position = Vector3(2.4,0.1,18)
	guard.rotation.y = 0.0
	create_hud()
	if not preview and DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func add_limb(key: String, at: Vector3, names: Array):
	var pivot := Node3D.new()
	avatar.add_child(pivot)
	pivot.position = at
	for part in avatar.find_children("*","MeshInstance3D",true,false):
		for n in names:
			if String(part.name).begins_with(n):
				part.reparent(pivot,true)
	limbs[key] = pivot

func create_hud():
	var ui := CanvasLayer.new()
	add_child(ui)
	var title := Label.new()
	title.text = "Z I R I"
	title.position = Vector2(32,23)
	title.add_theme_font_size_override("font_size",34)
	title.add_theme_color_override("font_color",Color(0.94,0.82,0.59))
	ui.add_child(title)
	var chapter := Label.new()
	chapter.position = Vector2(34,68)
	chapter.text = "RISE OF THE ZENATA  /  THE EASTERN FRONTIER"
	chapter.add_theme_font_size_override("font_size",14)
	ui.add_child(chapter)
	objective = Label.new()
	objective.position = Vector2(34,105)
	objective.text = "I. Enter the fortified settlement"
	objective.add_theme_font_size_override("font_size",19)
	ui.add_child(objective)
	prompt = Label.new()
	prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	prompt.position = Vector2(32,650)
	prompt.text = "WASD  Move   |   Mouse  Look   |   Shift  Sprint   |   E  Interact   |   Esc  Cursor"
	prompt.add_theme_font_size_override("font_size",16)
	ui.add_child(prompt)

func _unhandled_input(event):
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= event.relative.x * 0.003
		tilt = clampf(tilt - event.relative.y * 0.003,-0.65,0.35)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED else Input.MOUSE_MODE_CAPTURED
		elif event.keycode == KEY_E and mission == 1 and player.position.distance_to(guard.position) < 3.5:
			mission = 2
			objective.text = "II. Explore the settlement"
			prompt.text = "Guard: Welcome, Ziri. Our people await your leadership."
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _physics_process(delta):
	var axis := Vector2.ZERO
	axis.x = float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)) - float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT))
	axis.y = float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN)) - float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP))
	axis = axis.limit_length()
	orbit.rotation.y = yaw
	pitch.rotation.x = tilt
	var dir := Vector3(axis.x,0,axis.y).rotated(Vector3.UP,yaw)
	var speed := 6.5 if Input.is_physical_key_pressed(KEY_SHIFT) else 3.5
	player.velocity.x = move_toward(player.velocity.x,dir.x*speed,delta*18.0)
	player.velocity.z = move_toward(player.velocity.z,dir.z*speed,delta*18.0)
	if not player.is_on_floor():
		player.velocity.y -= 9.8*delta
	elif Input.is_physical_key_pressed(KEY_SPACE):
		player.velocity.y = 4.5
	player.move_and_slide()
	if dir.length() > 0.05:
		avatar.rotation.y = lerp_angle(avatar.rotation.y,atan2(dir.x,dir.z),minf(delta*12,1.0))
		gait += delta*(11.0 if speed>4 else 8.0)
	var motion := minf(Vector2(player.velocity.x,player.velocity.z).length()/3.5,1.0)
	for key in limbs:
		var pivot: Node3D = limbs[key]
		var phase := 1.0 if String(key).ends_with("L") else -1.0
		if String(key).begins_with("arm"):
			phase *= -0.65
		pivot.rotation.x = lerpf(pivot.rotation.x,sin(gait)*0.45*motion*phase,minf(delta*14,1.0))
	avatar.position.y = -0.925+absf(sin(gait))*0.035*motion
	if player.position.y < -10:
		player.position = Vector3(0,2.1,30)
	if mission == 0 and player.position.z < 21 and absf(player.position.x)<4:
		mission = 1
		objective.text = "II. Speak to the guard at the gate"
	if mission == 1 and player.position.distance_to(guard.position) < 3.5:
		prompt.text = "E  Speak to the guard"
	if preview:
		frames += 1
		if frames == 100:
			RenderingServer.force_draw()
			var img := get_viewport().get_texture().get_image()
			if img != null:
				img.save_png("res://../build/ziri-preview.png")
			get_tree().quit()
