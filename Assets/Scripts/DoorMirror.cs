using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// Shows what is behind the truck on the glass of a door mirror. It sees more than a flat mirror would, like the curved ones on real trucks.
    class DoorMirror
    {
        const float FieldOfView = 38, Outwards = 5, Down = 5; // degrees
        const float Out = 0.35f; // metres past the glass, to see along the side of a trailer

        readonly Transform truck;
        readonly Renderer glass;
        readonly Material[] before;
        readonly Material image;
        readonly RenderTexture picture;
        readonly Camera camera;

        public DoorMirror(Transform truck, string side, Material mirrorImage)
        {
            this.truck = truck;
            glass = truck.GetComponentsInChildren<Renderer>().First(r => r.name.EndsWith("_Mirror_" + side));
            before = glass.sharedMaterials;
            picture = new RenderTexture(320, 512, 24) { name = "Mirror " + side };
            image = new Material(mirrorImage) { mainTexture = picture };
            glass.sharedMaterials = before.Select(m => m.name == "M_Truck_Mirror" ? image : m).ToArray();

            camera = new GameObject("Mirror " + side).AddComponent<Camera>();
            camera.targetTexture = picture;
            camera.fieldOfView = FieldOfView;
            camera.farClipPlane = 400;
        }

        /// Moves with the truck, and takes a new picture this frame or keeps the last one.
        public void Follow(bool draw)
        {
            var side = Mathf.Sign(truck.InverseTransformPoint(glass.bounds.center).x);
            camera.transform.SetPositionAndRotation(glass.bounds.center + truck.right * (side * Out), truck.rotation * Quaternion.Euler(Down, 180 - side * Outwards, 0));
            camera.enabled = draw;
        }

        public void Remove()
        {
            if (glass) glass.sharedMaterials = before;
            if (camera) Object.Destroy(camera.gameObject);
            Object.Destroy(image);
            picture.Release();
            Object.Destroy(picture);
        }
    }
}
