using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

/// A grey stand-in for the dump truck: same size, bumper height and wheels. For trying out models; it is not in the game.
/// Drive with WASD or the arrow keys, brake with Space, switch between day and night with L.
[RequireComponent(typeof(Rigidbody))]
public class TestTruck : MonoBehaviour
{
    public readonly HashSet<string> Hits = new();
    public Rigidbody Body { get; private set; }
    public float Throttle, Steer;
    public bool Brake;

    readonly List<WheelCollider> wheels = new();
    readonly List<Light> headlights = new();
    string lastHit = "nothing";

    void Awake()
    {
        Body = GetComponent<Rigidbody>();
        Body.mass = 9000;
        AddBox("Bumper", new Vector3(0, 0.68f, 0.80f), new Vector3(2.6f, 0.45f, 0.5f));
        AddBox("Hood", new Vector3(0, 1.28f, 0.15f), new Vector3(2.28f, 1.2f, 1.42f));
        AddBox("Cab", new Vector3(0, 1.94f, -1.16f), new Vector3(2.28f, 1.92f, 1.34f));
        AddBox("Bed", new Vector3(0, 1.88f, -3.63f), new Vector3(2.5f, 1.7f, 2.9f));
        foreach (var z in new[] { 0f, -3.17f, -4.24f })
            foreach (var x in new[] { -1f, 1f })
                AddWheel(new Vector3(x, 0.71f, z));
        Body.centerOfMass = new Vector3(0, 0.9f, -1.9f);

        foreach (var x in new[] { -0.9f, 0.9f })
        {
            var lamp = new GameObject("Headlight").AddComponent<Light>();
            lamp.transform.SetParent(transform, false);
            lamp.transform.SetLocalPositionAndRotation(new Vector3(x, 1.1f, 1.1f), Quaternion.Euler(4, x * 4, 0));
            lamp.type = LightType.Spot;
            lamp.spotAngle = 60;
            lamp.range = 70;
            lamp.intensity = 400;
            lamp.color = new Color(1, 0.86f, 0.62f);
            lamp.enabled = false;
            headlights.Add(lamp);
        }
    }

    void AddBox(string label, Vector3 centre, Vector3 size)
    {
        var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
        box.name = label;
        box.transform.SetParent(transform, false);
        box.transform.localPosition = centre;
        box.transform.localScale = size;
    }

    void AddWheel(Vector3 place)
    {
        var wheel = new GameObject("Wheel").AddComponent<WheelCollider>();
        wheel.transform.SetParent(transform, false);
        wheel.transform.localPosition = place;
        wheel.radius = 0.51f;
        wheel.mass = 80;
        wheel.suspensionDistance = 0.4f;
        wheel.suspensionSpring = new JointSpring { spring = 90000, damper = 9000, targetPosition = 0.5f };
        wheels.Add(wheel);
        var look = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        DestroyImmediate(look.GetComponent<Collider>());
        look.transform.SetParent(wheel.transform, false);
        look.transform.localRotation = Quaternion.Euler(0, 0, 90);
        look.transform.localScale = new Vector3(1.02f, 0.17f, 1.02f);
    }

    void Update()
    {
        var keys = Keyboard.current;
        if (keys == null) return;
        float Axis(Key plus, Key alsoPlus, Key minus, Key alsoMinus) =>
            (keys[plus].isPressed || keys[alsoPlus].isPressed ? 1 : 0) - (keys[minus].isPressed || keys[alsoMinus].isPressed ? 1 : 0);
        Throttle = Axis(Key.W, Key.UpArrow, Key.S, Key.DownArrow);
        Steer = Axis(Key.D, Key.RightArrow, Key.A, Key.LeftArrow);
        Brake = keys.spaceKey.isPressed;
        if (keys.lKey.wasPressedThisFrame) SetNight(!headlights[0].enabled);
    }

    public void SetNight(bool night)
    {
        foreach (var lamp in headlights) lamp.enabled = night;
        RenderSettings.sun.intensity = night ? 0.03f : 1.5f;
        RenderSettings.ambientIntensity = night ? 0.08f : 1;
        RenderSettings.fog = night;
        RenderSettings.fogColor = new Color(0.012f, 0.018f, 0.028f);
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogDensity = 0.012f;
        var view = GetComponentInChildren<Camera>();
        view.clearFlags = night ? CameraClearFlags.SolidColor : CameraClearFlags.Skybox;
        view.backgroundColor = RenderSettings.fogColor;
    }

    void FixedUpdate() => Drive();

    /// One physics step of driving. Tests that step the physics themselves call this.
    public void Drive()
    {
        var tooFast = Vector3.Dot(Body.linearVelocity, transform.forward) * Mathf.Sign(Throttle) > 17;
        for (var i = 0; i < wheels.Count; i++)
        {
            if (i < 2) wheels[i].steerAngle = 32 * Steer;
            else wheels[i].motorTorque = tooFast ? 0 : 3500 * Throttle;
            wheels[i].brakeTorque = Brake ? 9000 : Throttle == 0 ? 400 : 0;
        }
    }

    void OnCollisionEnter(Collision hit)
    {
        Hits.Add(hit.collider.name);
        lastHit = hit.collider.name;
    }

    void OnGUI() => GUI.Label(new Rect(12, 8, 900, 24), $"WASD drive   Space brake   L day / night   {Body.linearVelocity.magnitude * 3.6f:0} km/h   Last hit: {lastHit}");
}
