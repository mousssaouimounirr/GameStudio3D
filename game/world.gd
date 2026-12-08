extends Node3D

var player: CharacterBody3D
var camera: Camera3D
var touch_origin := Vector2.ZERO
var touch_axis := Vector2.ZERO
var touch_id := -1

func _ready():
	var env := WorldEnvironment.new()
	var settings := Environment.new()
	var sky := Sky.new()
	sky.sky_material = ProceduralSkyMaterial.new()
	settings.sky = sky
	settings.background_mode = Environment.BG_SKY
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.environment = settings
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -35, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var landscape = load("res://assets/generated/world.glb").instantiate()
	add_child(landscape)
	for child in landscape.find_children("*", "MeshInstance3D", true, false):
		child.create_trimesh_collision()
	player = CharacterBody3D.new()
	add_child(player)
	player.position = Vector3(0, 3, 0)
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.height = 1.8
	collider.shape = capsule
	player.add_child(collider)
	var avatar = load("res://assets/generated/avatar.glb").instantiate()
	player.add_child(avatar)
	avatar.position.y = -0.9
	camera = Camera3D.new()
	player.add_child(camera)
	camera.position = Vector3(0, 3.2, 6)
	camera.rotation_degrees.x = -20
	camera.current = true
	var ui := CanvasLayer.new()
	add_child(ui)
	var hint := Label.new()
	hint.text = "GAMESTUDIO 3D  |  WASD / arrows • drag on left to move"
	hint.position = Vector2(24, 24)
	ui.add_child(hint)

func _input(event):
	if event is InputEventScreenTouch:
		if event.pressed and touch_id == -1 and event.position.x < get_viewport().get_visible_rect().size.x * 0.6:
			touch_id = event.index
			touch_origin = event.position
		elif not event.pressed and event.index == touch_id:
			touch_id = -1
			touch_axis = Vector2.ZERO
	if event is InputEventScreenDrag and event.index == touch_id:
		touch_axis = ((event.position - touch_origin) / 80.0).limit_length()

func _physics_process(delta):
	var axis := touch_axis
	axis.x += float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)) - float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT))
	axis.y += float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN)) - float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP))
	axis = axis.limit_length()
	player.velocity.x = axis.x * 5
	player.velocity.z = axis.y * 5
	if not player.is_on_floor():
		player.velocity.y -= 9.8 * delta
	elif Input.is_physical_key_pressed(KEY_SPACE):
		player.velocity.y = 5
	player.move_and_slide()
	if player.position.y < -15:
		player.position = Vector3(0, 3, 0)
