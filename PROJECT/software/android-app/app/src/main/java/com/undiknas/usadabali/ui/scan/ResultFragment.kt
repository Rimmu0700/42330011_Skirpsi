package com.undiknas.usadabali.ui.scan

import android.net.Uri
import android.os.Bundle
import android.view.View
import android.widget.ImageView
import androidx.fragment.app.Fragment
import com.undiknas.usadabali.R

/**
 * Day 2 stub: confirms the capture -> navigate -> display pipeline works end to end.
 * Day 3 replaces the body of this fragment with real TFLite classification
 * (loading both models, running inference, showing results side by side).
 */
class ResultFragment : Fragment(R.layout.fragment_result) {

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)

        val imageUriString = requireArguments().getString("imageUri") ?: ""
        val imagePreview = view.findViewById<ImageView>(R.id.imagePreview)
        imagePreview.setImageURI(Uri.parse(imageUriString))
    }
}
