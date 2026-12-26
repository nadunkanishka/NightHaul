using System.Linq;
using UnityEngine;

namespace NightHaul
{
    /// Shows what is behind the truck on the glass of a mirror. The door mirrors see more than flat ones would, like the curved ones on real trucks.
    /// The one inside looks through the back wall of the cab, down to the hitch.
    class TruckMirror
    {
        const float DoorView = 38, Outwards = 5, DoorDown = 5; // degrees
        const float Out = 0.35f; // metres past the glass, to see along the side of a trailer
        const float InsideView = 28, InsideDown = 11;          // degrees

        readonly Transform truck;
        readonly Renderer glass;
        readonly Material[] before;
        readonly Material image;
        readonly RenderTexture picture;
        readonly Camera camera;
        readonly Vector3 place; // of the camera, on the truck
        readonly Quaternion turn;

        /// The side is L or R, or In for the one inside. Null if the truck has no such mirror.
        public static TruckMirror Find(Transform truck, string side, Material mirrorImage)
        {
            var glass = truck.GetComponentsInChildren<Renderer>().FirstOrDefault(r => r.name.EndsWith("_Mirror_" + side));
            return glass ? new TruckMirror(truck, glass, side, mirrorImage) : null;
        }

        TruckMirror(Transform truck, Renderer glass, string side, Material mirrorImage)
        {
            (this.truck, this.glass) = (truck, glass);
            var inside = side == "In";
            before = glass.sharedMaterials;
            picture = new RenderTexture(inside ? 640 : 320, inside ? 160 : 512, 24) { name = "Mirror " + side };
            image = new Material(mirrorImage) { mainTexture = picture };
            glass.sharedMaterials = before.Select(m => m.name == "M_Truck_Mirror" ? image : m).ToArray();

            camera = new GameObject("Mirror " + side).AddComponent<Camera>();
            camera.targetTexture = picture;
            camera.fieldOfView = inside ? InsideView : DoorView;
            camera.farClipPlane = 400;

            place = truck.InverseTransformPoint(glass.bounds.center);
            var right = Mathf.Sign(place.x);
            if (inside)
            {
                turn = Quaternion.Euler(InsideDown, 180, 0);
                var cab = truck.GetComponentsInChildren<MeshFilter>().First(p => p.name.EndsWith("_Body"));
                camera.nearClipPlane = place.z - truck.InverseTransformPoint(cab.transform.TransformPoint(cab.sharedMesh.bounds.min)).z;
            }
            else
            {
                turn = Quaternion.Euler(DoorDown, 180 - right * Outwards, 0);
                place.x += right * Out;
            }
        }

        /// Moves with the truck, and takes a new picture this frame or keeps the last one.
        public void Follow(bool draw)
        {
            camera.transform.SetPositionAndRotation(truck.TransformPoint(place), truck.rotation * turn);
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
