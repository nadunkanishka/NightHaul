using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

/// Goes on a truck in NatureTest. It shows what the truck hit last, and L switches between day and night. For trying out models; it is not in the game.
public class CrashTester : MonoBehaviour
{
    public readonly HashSet<string> Hits = new();

    readonly List<Light> headlights = new();
    string lastHit = "nothing";

    void Awake()
    {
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

    void Update()
    {
        if (Keyboard.current != null && Keyboard.current.lKey.wasPressedThisFrame) SetNight(!headlights[0].enabled);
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
        var view = Camera.main;
        view.clearFlags = night ? CameraClearFlags.SolidColor : CameraClearFlags.Skybox;
        view.backgroundColor = RenderSettings.fogColor;
    }

    void OnCollisionEnter(Collision hit)
    {
        Hits.Add(hit.collider.name);
        lastHit = hit.collider.name;
    }

    void OnGUI() => GUI.Label(new Rect(12, 8, 900, 24), $"WASD drive   Space handbrake   V view   L day / night   {GetComponent<Rigidbody>().linearVelocity.magnitude * 3.6f:0} km/h   Last hit: {lastHit}");
}
